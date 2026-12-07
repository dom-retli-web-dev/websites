#!/usr/bin/env python3
"""Load a LeadSmart coverage export, fill in missing cities, and roll zips up to cities.

LeadSmart's export (https://affiliate-bid-coverage.leadsmartinc.com, "Export CSV") has one row
per zip x offer. About 1 in 9 rows has a zip but no city. Cities are filled in this order:

  1. the row's own city and state
  2. the city another row in the same export gives for that zip
  3. the GeoNames US postal code list (zipcodes/US.zip, see --get-zip-database)

Rows that still have no city are kept, listed under their zip, so nothing is dropped.

Examples:
  python3 leadsmart.py                          # newest leadsmart/coverage-*.csv
  python3 leadsmart.py leadsmart/coverage-2026-12-03.csv
  python3 leadsmart.py --get-zip-database       # download the GeoNames list once
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
LEADSMART_DIR = HERE / "leadsmart"
ZIP_DB = HERE / "zipcodes" / "US.zip"
ZIP_DB_URL = "https://download.geonames.org/export/zip/US.zip"

SOURCE_LEADSMART = "leadsmart"
SOURCE_SAME_FILE = "same zip, other row"
SOURCE_GEONAMES = "geonames"
SOURCE_NONE = "not found"


def newest_export(folder: Path = LEADSMART_DIR) -> Path:
    files = sorted(folder.glob("coverage-*.csv"))
    if not files:
        sys.exit(f"No coverage-*.csv in {folder}. Export it from LeadSmart and put it there.")
    return files[-1]  # names carry the date, so the last one is the newest


def parse_payout(text: str) -> tuple[float | None, bool]:
    """'497.50' -> (497.5, False); '$1–$75' -> (75.0, True)."""
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))]
    if not nums:
        return None, False
    return max(nums), len(nums) > 1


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
    req = Request(ZIP_DB_URL, headers={"User-Agent": "niche-check-script/1.0"})
    with urlopen(req, timeout=60) as resp:
        data = resp.read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        if "US.txt" not in zf.namelist():
            sys.exit("The downloaded file does not contain US.txt; not saved.")
    path.write_bytes(data)
    print(f"Saved {path} ({len(data) // 1024} KB). GeoNames data, CC BY 4.0, www.geonames.org")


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
    "city", "state", "offer", "payout_typical", "payout_min", "payout_max", "payout_is_range",
    "zip_count", "zips_city_looked_up", "city_source", "zips", "last_updated",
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
    p.add_argument("--get-zip-database", action="store_true",
                   help=f"download the GeoNames US postal code list to {ZIP_DB.relative_to(HERE)}")
    args = p.parse_args(argv)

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
