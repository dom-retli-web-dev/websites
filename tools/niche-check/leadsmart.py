#!/usr/bin/env python3
"""Download LeadSmart's coverage export, fill in missing cities, and roll zips up to cities.

--download fetches the same data as the "Export CSV" button on
https://affiliate-bid-coverage.leadsmartinc.com, the same way the button does: the page's own
database queries, one offer at a time, 1,000 rows per request. It adds one column the button
leaves out: offer_key. The page's offer list also carries group names such as "CPL Call (Pay on
Appointment)". They are left out: they contradict each other (Plumbing is "Main" in one field and
"Pay on Appointment" in the other), and LeadSmart said in Dec 2026 that every offer is paid per
call (see offers.csv).

The export has one row per zip x offer. About 1 in 9 rows has a zip but no city. Cities are
filled in this order:

  1. the row's own city and state
  2. the city another row in the same export gives for that zip
  3. the GeoNames US postal code list (zipcodes/US.zip, see --get-zip-database)

Rows that still have no city are kept, listed under their zip, so nothing is dropped.

Examples:
  python3 leadsmart.py --download               # today's export into leadsmart/
  python3 leadsmart.py                          # newest leadsmart/coverage-*.csv
  python3 leadsmart.py leadsmart/coverage-2026-12-03.csv
  python3 leadsmart.py --get-zip-database       # download the GeoNames list once
"""

from __future__ import annotations

import argparse
import csv
import http.client
import io
import json
import re
import statistics
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
LEADSMART_DIR = HERE / "leadsmart"
ZIP_DB = HERE / "zipcodes" / "US.zip"
ZIP_DB_URL = "https://download.geonames.org/export/zip/US.zip"
POPULATION_FILE = HERE / "zipcodes" / "population.csv"
# Census Bureau, American Community Survey 5-year estimates, table B01003 (total population),
# every geography in one pipe-separated file; the zip code (ZCTA) rows are kept.
POPULATION_URL = ("https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/"
                  "data/5YRData/acsdt5y{year}-b01003.dat")

COVERAGE_SITE = "https://affiliate-bid-coverage.leadsmartinc.com"
USER_AGENT = "niche-check-script/1.0"
# Offer groups the main coverage page leaves out (they have their own pages).
EXCLUDED_GROUPS = {"legal", "facebook marketplace"}
PEST_CONTROL_RANGE = "$1–$75"  # the page shows this instead of a number for pest control
EXPORT_FIELDS = ["zip", "city", "state", "ringba_offer_name", "top_payout", "last_updated",
                 "offer_key"]

SOURCE_LEADSMART = "leadsmart"
SOURCE_SAME_FILE = "same zip, other row"
SOURCE_GEONAMES = "geonames"
SOURCE_NONE = "not found"


def newest_export(folder: Path = LEADSMART_DIR) -> Path:
    files = sorted(folder.glob("coverage-*.csv"))
    if not files:
        sys.exit(f"No coverage-*.csv in {folder}. Run `python3 leadsmart.py --download`.")
    return files[-1]  # names carry the date, so the last one is the newest


# ------------------------------------------------------------------ download
def _http(url: str, headers: dict | None = None, data: bytes | None = None, tries: int = 5) -> bytes:
    """GET (or POST with data), retrying replies that get cut off or fail on the server side."""
    hdrs = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity", **(headers or {})}
    for attempt in range(tries):
        try:
            with urlopen(Request(url, data=data, headers=hdrs), timeout=90) as resp:
                return resp.read()
        except HTTPError as e:
            if e.code < 500 or attempt == tries - 1:
                raise
        except (http.client.IncompleteRead, URLError, ConnectionError, TimeoutError):
            if attempt == tries - 1:
                raise
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def _http_resumable(url: str, tries: int = 20) -> bytes:
    """GET a large file, keeping what arrived when the connection is cut off and asking for the
    rest from there. Python's downloads of the Census file kept getting cut off short of the end."""
    out, total, failures = bytearray(), None, 0
    while total is None or len(out) < total:
        headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
        if out:
            headers["Range"] = f"bytes={len(out)}-"
        try:
            with urlopen(Request(url, headers=headers), timeout=90) as resp:
                if resp.status == 206:
                    total = int(resp.headers["Content-Range"].rsplit("/", 1)[1])
                else:  # the whole file (or a web page), from the start
                    out = bytearray()
                    length = resp.headers.get("Content-Length")
                    total = int(length) if length else None
                while True:
                    chunk = resp.read(1 << 16)
                    if not chunk:
                        break
                    out += chunk
            if total is None:
                break  # no length given: whatever arrived is all of it
        except HTTPError:
            raise
        except (http.client.IncompleteRead, URLError, ConnectionError, TimeoutError):
            failures += 1
            if failures >= tries:
                raise
            time.sleep(1.5)
    return bytes(out)


class CoverageApi:
    """The database behind LeadSmart's coverage page. The address and the public read-only key
    are read from the page's own script each time, so a change on their side is picked up."""

    def __init__(self) -> None:
        html = _http(COVERAGE_SITE + "/").decode("utf-8", "replace")
        scripts = re.findall(r'src="(/assets/[^"]+\.js)"', html)
        for path in scripts:
            js = _http_resumable(COVERAGE_SITE + path).decode("utf-8", "replace")
            base = re.search(r'"(https://[\w.-]+\.(?:lovable\.cloud|supabase\.co))"', js)
            key = re.search(r'"(sb_publishable_[\w-]+|eyJ[\w-]+\.[\w-]+\.[\w-]+)"', js)
            if base and key:
                self.base, self.key = base.group(1), key.group(1)
                return
        raise RuntimeError("Could not find the coverage page's data address. The page may have changed.")

    def _rest(self, path: str, params: dict | None = None, body: dict | None = None):
        url = f"{self.base}/rest/v1/{path}" + (f"?{urlencode(params)}" if params else "")
        headers = {"apikey": self.key, "Authorization": f"Bearer {self.key}",
                   "Accept": "application/json", "Content-Type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        return json.loads(_http(url, headers, data))

    def last_sync(self) -> dict | None:
        rows = self._rest("rpc/get_last_sync", body={})
        return rows[0] if rows else None

    def offers(self) -> list[dict]:
        """The offers the coverage page lists, as the page picks them: enabled, not legal or
        Facebook Marketplace, first entry per offer key."""
        rows = self._rest("verticals", {
            "select": "slug,name,enabled,sort_order,group_label,offer_key,offer_name,offer_group",
            "order": "sort_order"})
        out = {}
        for v in rows:
            if not v.get("enabled"):
                continue
            key = v.get("offer_key") or v.get("slug")
            group = v.get("offer_group") or v.get("group_label") or "Other"
            if group.lower() in EXCLUDED_GROUPS or key in out:
                continue
            out[key] = {"key": key, "name": v.get("offer_name") or v.get("name"), "group": group}
        return list(out.values())

    def bids(self, offer_key: str, page: int = 1000) -> list[dict]:
        rows, last_zip = [], ""
        while True:
            params = {"select": "zip,city,state,offer_key,offer_name,top_payout,last_updated",
                      "offer_key": f"eq.{offer_key}", "order": "zip.asc", "limit": str(page)}
            if last_zip:
                params["zip"] = f"gt.{last_zip}"
            try:
                batch = self._rest("offer_bids", params)
            except http.client.IncompleteRead:
                # Cut off on every try. Long replies get cut off more, so ask for fewer rows.
                if page <= 125:
                    raise
                page //= 2
                continue
            rows.extend(batch)
            if len(batch) < page:
                return rows
            last_zip = batch[-1]["zip"]


def clean_offer_name(name: str) -> str:
    """The page drops the word CPL from offer names; so do we, so names match offers.csv."""
    return " ".join(w for w in name.split() if w.upper() != "CPL").strip()


def download_export(folder: Path = LEADSMART_DIR, force: bool = False) -> Path | None:
    """Save today's LeadSmart coverage as coverage-<date of LeadSmart's last refresh>.csv.
    Returns the file, or None when LeadSmart is refreshing right now."""
    api = CoverageApi()
    sync = api.last_sync() or {}
    if sync.get("status") == "running":
        print("LeadSmart is refreshing its payouts right now (it starts at 8am Central). Try again shortly.")
        return None
    refreshed = (sync.get("finished_at") or sync.get("started_at") or "")[:10]
    if not refreshed:
        refreshed = time.strftime("%Y-%m-%d")
    out = folder / f"coverage-{refreshed}.csv"
    if out.exists() and not force:
        print(f"{out.name} is already downloaded (LeadSmart last refreshed {refreshed}).")
        return out
    if sync.get("status") and sync["status"] not in ("completed", "succeeded"):
        print(f"Note: LeadSmart's last refresh finished as '{sync['status']}', so some offers may "
              f"still show older payouts.")

    offers = api.offers()
    rows = []
    for o in offers:
        got = api.bids(o["key"])
        rows.extend(got)
        print(f"  {clean_offer_name(o['name'])[:50]:50} {len(got):7,} zips", flush=True)

    rows.sort(key=lambda r: (r["top_payout"] is None, -(r["top_payout"] or 0), r["zip"], r["offer_key"]))
    folder.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(EXPORT_FIELDS)
        for r in rows:
            if r["offer_key"] == "pest-control":
                payout = PEST_CONTROL_RANGE
            else:
                payout = f"{float(r['top_payout']):.2f}" if r["top_payout"] is not None else ""
            w.writerow([r["zip"], r["city"] or "", r["state"] or "", clean_offer_name(r["offer_name"] or ""),
                        payout, r["last_updated"] or "", r["offer_key"]])
    tmp.replace(out)
    print(f"Saved {out.name}: {len(rows):,} rows, {len(offers)} offers.")
    if len(rows) < 100_000:
        print("Warning: far fewer rows than usual (about 250,000). LeadSmart may have been mid-refresh; "
              "rerun with --force later to replace it.")
    return out


def parse_payout(text: str) -> tuple[float | None, bool]:
    """'497.50' -> (497.5, False). A range counts as its midpoint: '$1–$75' -> (38.0, True).
    LeadSmart shows a range only where the rate varies (pest control), so the top of the range
    would overstate it."""
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))]
    if not nums:
        return None, False
    if len(nums) > 1:
        return round((min(nums) + max(nums)) / 2, 2), True
    return nums[0], False


def load_zip_database(path: Path = ZIP_DB) -> dict[str, tuple[str, str]]:
    """zip -> (place name, state code) from the GeoNames US file, or {} if it is not there."""
    if not path.exists():
        return {}
    out = {}
    with zipfile.ZipFile(path) as zf:
        with zf.open("US.txt") as fh:
            for line in io.TextIOWrapper(fh, encoding="utf-8"):
                parts = line.rstrip("\n").split("\t")
                if len(parts) > 4 and parts[1] and parts[2]:
                    out[parts[1]] = (parts[2], parts[4])
    return out


def download_zip_database(path: Path = ZIP_DB) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _http(ZIP_DB_URL)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        if "US.txt" not in zf.namelist():
            sys.exit("The downloaded file does not contain US.txt; not saved.")
    path.write_bytes(data)
    print(f"Saved {path} ({len(data) // 1024} KB). GeoNames data, CC BY 4.0, www.geonames.org")


def load_population(path: Path = POPULATION_FILE) -> dict[str, int]:
    """zip -> people living there, or {} if the file is not there."""
    if not path.exists():
        return {}
    with path.open(newline="") as fh:
        return {r["zip"]: int(r["population"]) for r in csv.DictReader(fh)}


def download_population(path: Path = POPULATION_FILE) -> None:
    """Population of every zip code from the Census Bureau's newest 5-year survey. The national
    file (about 18 MB) is read once and only the zip code rows are saved (about 0.4 MB)."""
    this_year = time.localtime().tm_year
    for year in (this_year - 1, this_year - 2, this_year - 3):
        try:
            data = _http_resumable(POPULATION_URL.format(year=year))
        except HTTPError as e:
            if e.code == 404:
                continue  # that year is not published yet
            raise
        lines = data.decode("utf-8", "replace").splitlines()
        header = lines[0].split("|") if lines else []
        if "GEO_ID" not in header:
            continue  # an unpublished year can come back as a "Request Rejected" web page
        geo = header.index("GEO_ID")
        est = next(i for i, h in enumerate(header) if h.upper().endswith("E001"))
        pop = {}
        for line in lines[1:]:
            parts = line.split("|")
            m = re.fullmatch(r"860\w*US(\d{5})", parts[geo])
            if m and parts[est].strip():
                pop[m.group(1)] = int(float(parts[est]))
        if len(pop) < 30000:
            sys.exit(f"Only {len(pop):,} zip codes found in the {year} file; not saved.")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["zip", "population"])
            w.writerows(sorted(pop.items()))
        tmp.replace(path)
        print(f"Saved {path} ({len(pop):,} zip codes). U.S. Census Bureau, American Community "
              f"Survey {year - 4}-{year} 5-year estimates, table B01003.")
        return
    sys.exit("No Census population file found for the last three years.")


def load_coverage(path: Path, zip_db: dict[str, tuple[str, str]] | None = None) -> list[dict]:
    """The export's rows, each with city/state filled where possible and these added:
    payout (float), payout_is_range (bool), city_source (where the city came from)."""
    with path.open(newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))

    # What the export itself says each zip is, from the rows that have a city.
    seen = defaultdict(Counter)
    for r in rows:
        city, state = r["city"].strip(), r["state"].strip()
        if city:
            seen[r["zip"]][(city, state)] += 1
    same_file = {z: names.most_common(1)[0][0] for z, names in seen.items()}

    zip_db = zip_db if zip_db is not None else load_zip_database()
    for r in rows:
        r["zip"] = r["zip"].strip()
        r["city"], r["state"] = r["city"].strip(), r["state"].strip()
        r["payout"], r["payout_is_range"] = parse_payout(r["top_payout"])
        if r["city"]:
            r["city_source"] = SOURCE_LEADSMART
        elif r["zip"] in same_file:
            r["city"], r["state"] = same_file[r["zip"]]
            r["city_source"] = SOURCE_SAME_FILE
        elif r["zip"] in zip_db:
            r["city"], r["state"] = zip_db[r["zip"]]
            r["city_source"] = SOURCE_GEONAMES
        else:
            r["city_source"] = SOURCE_NONE
    return rows


def city_key(r: dict) -> tuple[str, str]:
    """Group the same city whatever the spelling case ('Fort Mcdowell' / 'Fort McDowell').
    A row with no city is grouped on its own zip."""
    if r["city"]:
        return (r["city"].lower(), r["state"].upper())
    return ("zip " + r["zip"], "")


CITY_FIELDS = [
    "city", "state", "offer", "payout_typical", "payout_min", "payout_max",
    "payout_is_range", "zip_count", "zips_city_looked_up", "city_source", "zips", "last_updated",
]


def roll_up_cities(rows: list[dict]) -> list[dict]:
    """One row per city x offer, best typical payout first."""
    groups = defaultdict(list)
    for r in rows:
        if r["payout"] is not None:
            groups[(city_key(r), r["ringba_offer_name"])].append(r)

    out = []
    for (_, offer), rs in groups.items():
        pays = [r["payout"] for r in rs]
        # Show the export's own spelling of the city when it has one.
        named = [r for r in rs if r["city_source"] == SOURCE_LEADSMART] or rs
        sources = Counter(r["city_source"] for r in rs)
        out.append({
            "city": named[0]["city"],
            "state": named[0]["state"],
            "offer": offer,
            "payout_typical": round(statistics.median(pays), 2),
            "payout_min": min(pays),
            "payout_max": max(pays),
            "payout_is_range": any(r["payout_is_range"] for r in rs),
            "zip_count": len({r["zip"] for r in rs}),
            "zips_city_looked_up": sum(1 for r in rs if r["city_source"] != SOURCE_LEADSMART),
            "city_source": "; ".join(f"{s} {n}" for s, n in sources.most_common()),
            "zips": " ".join(sorted({r["zip"] for r in rs})),
            "last_updated": max(r["last_updated"] for r in rs)[:10],
        })
    out.sort(key=lambda c: (-c["payout_typical"], c["state"], c["city"], c["offer"]))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Fill missing cities in a LeadSmart export and roll up to cities.")
    p.add_argument("export", nargs="?", type=Path, help="coverage CSV (default: newest in leadsmart/)")
    p.add_argument("--out", type=Path, help="city CSV to write (default: next to the export)")
    p.add_argument("--download", action="store_true",
                   help="download today's coverage from LeadSmart into leadsmart/")
    p.add_argument("--force", action="store_true", help="with --download: replace today's file")
    p.add_argument("--get-zip-database", action="store_true",
                   help=f"download the GeoNames US postal code list to {ZIP_DB.relative_to(HERE)}")
    p.add_argument("--get-population", action="store_true",
                   help=f"download each zip code's population (Census Bureau) to "
                        f"{POPULATION_FILE.relative_to(HERE)}")
    args = p.parse_args(argv)

    if args.download:
        return 0 if download_export(force=args.force) else 1

    if args.get_population:
        download_population()
        if not (args.export or args.get_zip_database):
            return 0

    if args.get_zip_database:
        download_zip_database()
        if not args.export:
            return 0

    path = args.export or newest_export()
    zip_db = load_zip_database()
    if not zip_db:
        print(f"Note: no zip database at {ZIP_DB.relative_to(HERE)}, so cities are only filled from "
              f"the export itself. Run with --get-zip-database to add it.")
    rows = load_coverage(path, zip_db)

    sources = Counter(r["city_source"] for r in rows)
    print(f"{path.name}: {len(rows):,} rows")
    for s in (SOURCE_LEADSMART, SOURCE_SAME_FILE, SOURCE_GEONAMES, SOURCE_NONE):
        zips = len({r['zip'] for r in rows if r['city_source'] == s})
        print(f"  city from {s:20} {sources.get(s, 0):8,} rows  {zips:6,} zips")

    cities = roll_up_cities(rows)
    out = args.out or path.with_name(path.stem.replace("coverage", "cities") + ".csv")
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CITY_FIELDS)
        w.writeheader()
        w.writerows(cities)
    print(f"{len(cities):,} city x offer rows -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
