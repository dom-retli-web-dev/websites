#!/usr/bin/env python3
"""Run Rank Expand Niche Validator searches from the command line and save the reports.

Talks to the same JSON API the page at https://tool.rankexpand.com/members uses:
  GET  /api/locations?q=...   -> location codes for a city name
  POST /api/validate          -> the scored report
  POST /api/subniches         -> long-tail sub-niches (members only)
  POST /api/member-unlock     -> exchanges the Academy access code for a session cookie

Only the Python standard library is used, so there is nothing to install.

Examples:
  python3 niche_check.py "bathroom remodel" "Livonia, Michigan"
  python3 niche_check.py --batch                # runs searches.csv next to this script
  python3 niche_check.py --batch other.csv --subniches
  python3 niche_check.py --login
"""

from __future__ import annotations

import argparse
import csv
import getpass
import json
import os
import re
import sys
import time
from datetime import datetime
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

BASE = "https://tool.rankexpand.com"
HERE = Path(__file__).resolve().parent
SESSION_FILE = HERE / ".session-cookies.txt"
DEFAULT_OUT = HERE / "reports"
DEFAULT_BATCH = HERE / "searches.csv"
CODE_ENV = "NICHE_CHECK_CODE"
USER_AGENT = "niche-check-script/1.0"

FACTOR_ORDER = ["ticket", "demand", "competition", "mapPack"]


class RateLimited(Exception):
    pass


class ToolError(Exception):
    pass


# --------------------------------------------------------------------- client
class Client:
    def __init__(self, session_file: Path = SESSION_FILE):
        self.session_file = session_file
        self.jar = MozillaCookieJar(str(session_file))
        if session_file.exists():
            try:
                self.jar.load(ignore_discard=True)
            except Exception:
                pass  # a corrupt session file just means logging in again
        self.opener = build_opener(HTTPCookieProcessor(self.jar))

    def _send(self, method: str, path: str, body: dict | None = None, timeout: int = 120):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(BASE + path, data=data, method=method)
        req.add_header("User-Agent", USER_AGENT)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                return resp.status, resp.read(), resp.headers.get("Content-Type", "")
        except HTTPError as e:
            return e.code, e.read(), e.headers.get("Content-Type", "")
        except URLError as e:
            raise ToolError(f"Could not reach {BASE}: {e.reason}") from e

    def _json(self, method: str, path: str, body: dict | None = None, timeout: int = 120):
        status, raw, _ = self._send(method, path, body, timeout)
        try:
            parsed = json.loads(raw.decode() or "{}")
        except ValueError:
            raise ToolError(f"{path} returned something that is not JSON (HTTP {status}).")
        return status, parsed

    def save(self) -> None:
        self.jar.save(ignore_discard=True)
        try:
            os.chmod(self.session_file, 0o600)
        except OSError:
            pass

    def is_member(self) -> bool:
        status, raw, _ = self._send("GET", "/members")
        return status == 200 and b"__MEMBER_AUTHED__=true" in raw

    def unlock(self, code: str) -> None:
        status, body = self._json("POST", "/api/member-unlock", {"code": code})
        if not body.get("ok"):
            raise ToolError(body.get("error") or f"That code did not work (HTTP {status}).")
        self.save()

    def locations(self, query: str) -> list[dict]:
        """The tool's location matches for a city or zip, best first."""
        _, body = self._json("GET", "/api/locations?" + urlencode({"q": query}))
        return body.get("locations") or []

    def find_location(self, query: str) -> dict:
        locations = self.locations(query)
        if not locations:
            raise ToolError(f'No location matched "{query}". Try "City, State".')
        return locations[0]

    def validate(self, niche: str, location_code: int) -> dict:
        status, body = self._json(
            "POST", "/api/validate", {"niche": niche, "locationCode": location_code}, timeout=180
        )
        if status == 429 and body.get("limited"):
            raise RateLimited(body.get("message") or "The tool's daily limit was reached.")
        if body.get("error"):
            raise ToolError(body["error"])
        if "report" not in body:
            raise ToolError(f"Unexpected response from the tool (HTTP {status}).")
        return body

    def subniches(self, niche: str, location_name: str) -> list:
        status, body = self._json(
            "POST", "/api/subniches", {"niche": niche, "locationName": location_name}, timeout=180
        )
        if status == 429 and body.get("limited"):
            raise RateLimited(body.get("message") or "The tool's daily limit was reached.")
        if body.get("error"):
            raise ToolError(body["error"])
        return body.get("subniches") or []

    def screenshot(self, slug: str, tries: int = 4, wait: float = 5.0) -> bytes | None:
        # The page retries the image a few times, 5 seconds apart, since it may still be rendering.
        for attempt in range(tries):
            if attempt:
                time.sleep(wait)
            status, raw, ctype = self._send("GET", "/shot/" + quote(slug) + ".png", timeout=60)
            if status == 200 and ctype.startswith("image/"):
                return raw
        return None


def ensure_member(client: Client) -> None:
    """Make sure the saved session is a member session, logging in if needed."""
    if client.is_member():
        return
    code = os.environ.get(CODE_ENV, "").strip()
    if not code:
        if not sys.stdin.isatty():
            raise ToolError(
                f"Not logged in. Run `python3 {Path(__file__).name} --login` once in a terminal, "
                f"or set {CODE_ENV}."
            )
        code = getpass.getpass("Rank Expand access code (input hidden): ").strip()
    client.unlock(code)
    if not client.is_member():
        raise ToolError("The code was accepted but the session still is not a member session.")
    print(f"Logged in. Session saved to {client.session_file.name}.")


# ------------------------------------------------------------------ formatting
def place_of(location_name: str) -> str:
    parts = location_name.split(",")
    if len(parts) >= 3:
        return f"{parts[0]}, {parts[-2]}"
    return parts[0]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def money(n) -> str:
    return "-" if n is None else f"${n:,.0f}"


def num(n) -> str:
    return "-" if n is None else f"{n:,}"


def md_cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def signal_takes(report: dict) -> list[tuple[dict, str]]:
    """The one-line read under each factor, same wording as the web page."""
    s, f = report["stats"], report["factors"]
    m = s.get("money")
    if m and m.get("basis") == "industry":
        ticket = (f"A typical {m['matchedService']} job runs "
                  f"{money(m['jobValueLow'])} to {money(m['jobValueHigh'])}.")
    elif m and s.get("avgCpc") is not None:
        ticket = f"Businesses pay ${s['avgCpc']:.2f} for one ad click. A ranked site earns that attention free."
    else:
        ticket = "No ad price data on these exact terms. Check what one real job sells for."

    demand = f"{num(s.get('totalVolume'))} searches a month across the core terms"
    demand += ", measured city wide." if s.get("usedCityFallback") else "."

    heat, ads, dirs = s.get("adHeat"), s.get("adsOnPage"), s.get("directoryCount") or 0
    if heat is not None and heat >= 4:
        comp = f"Advertisers pay about {heat}% of a whole job per click here. That is a crowded fight."
    elif ads == 0:
        comp = "No ads on the results page"
        if dirs >= 2:
            comp += f" and directories hold {dirs} of the top 5 spots"
        comp += ". Nobody is fighting hard for this yet."
    elif dirs >= 2:
        comp = f"Directories like Yelp hold {dirs} of the top 5 spots. The field is soft and beatable."
    else:
        comp = "Mostly small local sites up top, the kind a focused site can outrank."

    if (s.get("packCount") or 0) > 0:
        weakest = s.get("weakestReviews")
        pack = f"The weakest map pack business has {weakest if weakest is not None else 'few'} reviews"
        if (s.get("noWebsiteCount") or 0) > 0:
            pack += f" and {s['noWebsiteCount']} of them have no real website"
        pack += "."
    else:
        pack = "No map pack here, so the organic results are wide open to own."

    return [(f["ticket"], ticket), (f["demand"], demand), (f["competition"], comp), (f["mapPack"], pack)]


def report_markdown(result: dict) -> str:
    r = result["report"]
    s = r.get("stats") or {}
    q = result["query"]
    out = [f"# {r['niche'].title()} in {place_of(r['locationName'])}", ""]
    out.append(f"**Score: {r['overall']} / 100, grade {r['grade']}**")
    meta = [f"Pulled {result['fetchedAt']}"]
    if result.get("cached"):
        meta.append("the tool served a score from earlier this month")
    meta.append(f"location matched: {q['locationLabel']} (code {q['locationCode']})")
    out += ["", "_" + "; ".join(meta) + "_", ""]

    if r.get("locked"):
        out += ["> The tool returned a locked report (not logged in as a member), so only the",
                "> headline scores are available.", ""]

    out += ["| Factor | Grade | Score |", "| --- | --- | --- |"]
    for k in FACTOR_ORDER:
        fac = r["factors"][k]
        out.append(f"| {md_cell(fac['label'])} | {fac['grade']} | {fac.get('score', '-')} |")
    out.append("")

    if r.get("locked"):
        return "\n".join(out)

    out += ["## Verdict", "", r.get("verdict", ""), ""]
    if s.get("usedCityFallback"):
        out += ["_Search demand is measured across the wider area; competition and the map pack "
                "are specific to the exact location._", ""]

    m = s.get("money")
    if m:
        out += ["## What this niche pays", "",
                f"- Average job: {money(m['jobValueLow'])} - {money(m['jobValueHigh'])}",
                f"- One lead sells for: {money(m['leadValueLow'])} - {money(m['leadValueHigh'])}",
                f"- One site sending 10 leads a month: {money(m['leadValueLow'] * 10)} - "
                f"{money(m['leadValueHigh'] * 10)}/mo"]
        if m.get("basis") == "industry":
            out.append(f"- Basis: typical industry pricing for {m.get('matchedService')}")
        else:
            out.append("- Basis: what advertisers pay per click in this market")
        out.append("")

    out += ["## The signals at a glance", ""]
    for fac, take in signal_takes(r):
        out.append(f"- **{fac['label']}: {fac['grade']}** ({fac.get('score', '-')}). {take}")
    out.append("")

    out += ["## Map pack signals", ""]
    pack_count = s.get("packCount") or 0
    out.append(f"- Map pack showing: {'Yes, ' + str(pack_count) + ' spots' if pack_count else 'No'}")
    if pack_count:
        if s.get("weakestReviews") is not None:
            out.append(f"- Weakest player: {s['weakestReviews']} reviews")
        if s.get("packMaxReviews") is not None:
            out.append(f"- Strongest player: {s['packMaxReviews']} reviews")
        out.append(f"- Without a real website: {s.get('noWebsiteCount', 0)} of {pack_count}")
    out.append(f"- Directories holding organic spots: {s.get('directoryCount', 0)} of top 5")
    if s.get("adsOnPage") is not None:
        out.append(f"- Ads on the results page: {'None' if s['adsOnPage'] == 0 else s['adsOnPage']}")
    if s.get("adHeat") is not None:
        out.append(f"- Ad spend per click vs job value: {s['adHeat']}%")
    out.append("")

    out += ["## The keywords behind the score", "",
            "| Keyword | Monthly searches | Cost per click |", "| --- | ---: | ---: |"]
    for k in s.get("keywords") or []:
        cpc = f"${k['cpc']:.2f}" if k.get("cpc") else "-"
        out.append(f"| {md_cell(k['keyword'])} | {num(k.get('volume'))} | {cpc} |")
    out.append("")

    out += ["## Who owns the map pack right now", ""]
    biz = s.get("packBusinesses") or []
    if biz:
        out += ["| Business | Rating | Reviews | Website |", "| --- | ---: | ---: | --- |"]
        for b in biz:
            rating = f"{b['rating']:.1f}" if b.get("rating") is not None else "-"
            out.append(f"| {md_cell(b.get('title', ''))} | {rating} | {num(b.get('reviews'))} | "
                       f"{'Yes' if b.get('hasWebsite') else 'No'} |")
    else:
        out.append("No map pack showed for this search.")
    out.append("")

    subs = result.get("subniches")
    if subs is not None:
        out += ["## Sub-niches", ""]
        if subs:
            out += ["| Keyword | Monthly searches | Cost per click | Competition |",
                    "| --- | ---: | ---: | --- |"]
            for sn in subs:
                out.append(f"| {md_cell(sn['keyword'])} | {num(sn.get('volume'))} | "
                           f"${(sn.get('cpc') or 0):.2f} | {sn.get('competitionLabel', '-')} |")
        else:
            out.append("Nothing usable came back under this one.")
        out.append("")

    if result.get("screenshotFile"):
        out += ["## The actual search results", "", f"![Search results]({result['screenshotFile']})", ""]

    out.append(f"Shareable report: {result['reportUrl']}")
    return "\n".join(out) + "\n"


SUMMARY_FIELDS = [
    "fetched_at", "niche", "location", "overall", "grade",
    "ticket_grade", "ticket_score", "demand_grade", "demand_score",
    "competition_grade", "competition_score", "map_pack_grade", "map_pack_score",
    "total_volume", "avg_cpc", "job_value_low", "job_value_high", "lead_value_low", "lead_value_high",
    "map_pack_count", "weakest_reviews", "no_website_count", "directory_count", "ads_on_page",
    "cached", "locked", "report_url", "file",
]


def summary_row(result: dict, file_stem: str) -> dict:
    r, s = result["report"], result["report"].get("stats") or {}
    m = s.get("money") or {}
    f = r["factors"]
    row = {
        "fetched_at": result["fetchedAt"],
        "niche": r["niche"],
        "location": result["query"]["locationLabel"],
        "overall": r["overall"],
        "grade": r["grade"],
        "total_volume": s.get("totalVolume"),
        "avg_cpc": s.get("avgCpc"),
        "job_value_low": m.get("jobValueLow"),
        "job_value_high": m.get("jobValueHigh"),
        "lead_value_low": m.get("leadValueLow"),
        "lead_value_high": m.get("leadValueHigh"),
        "map_pack_count": s.get("packCount"),
        "weakest_reviews": s.get("weakestReviews"),
        "no_website_count": s.get("noWebsiteCount"),
        "directory_count": s.get("directoryCount"),
        "ads_on_page": s.get("adsOnPage"),
        "cached": result.get("cached"),
        "locked": bool(r.get("locked")),
        "report_url": result["reportUrl"],
        "file": file_stem,
    }
    for key, col in [("ticket", "ticket"), ("demand", "demand"),
                     ("competition", "competition"), ("mapPack", "map_pack")]:
        row[f"{col}_grade"] = f[key].get("grade")
        row[f"{col}_score"] = f[key].get("score")
    return row


def append_summary(out_dir: Path, row: dict) -> None:
    path = out_dir / "summary.csv"
    new = not path.exists()
    with path.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SUMMARY_FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


# ------------------------------------------------------------------------ run
def report_stem(niche: str, location_name: str) -> str:
    """File name (without extension) a report is saved under."""
    return f"{slugify(niche)}__{slugify(place_of(location_name))}"


def run_one(client: Client, niche: str, location: str, out_dir: Path,
            want_subniches: bool, want_screenshot: bool,
            loc: dict | None = None, reuse_this_month: bool = False) -> dict:
    """Score one niche and save its report. Pass `loc` (a /api/locations entry) to skip the
    location lookup. With reuse_this_month, a report already saved this month is returned
    instead of running the check again. The result's "file" is the saved report's name."""
    loc = loc or client.find_location(location)
    stem = report_stem(niche, loc["name"])
    saved = out_dir / f"{stem}.json"
    if reuse_this_month and saved.exists():
        previous = json.loads(saved.read_text())
        if previous.get("fetchedAt", "")[:7] == datetime.now().strftime("%Y-%m"):
            print(f'"{niche}" in {loc["label"]}: already checked this month, reusing it')
            print(summary_line(previous))
            previous["file"] = stem
            previous["reused"] = True
            return previous

    print(f'Scoring "{niche}" in {loc["label"]} ...', flush=True)
    body = client.validate(niche, loc["code"])
    report = body["report"]

    result = {
        "query": {"niche": niche, "location": location,
                  "locationLabel": loc["label"], "locationCode": loc["code"]},
        "fetchedAt": datetime.now().isoformat(timespec="seconds"),
        "cached": body.get("cached", False),
        "reportUrl": f"{BASE}/r/{report.get('slug', '')}",
        "report": report,
    }

    out_dir.mkdir(parents=True, exist_ok=True)

    if want_subniches and not report.get("locked"):
        result["subniches"] = client.subniches(report["niche"], report["locationName"])
    if want_screenshot and report.get("slug") and not report.get("locked"):
        png = client.screenshot(report["slug"])
        if png:
            (out_dir / f"{stem}.png").write_bytes(png)
            result["screenshotFile"] = f"{stem}.png"
        else:
            print("  (search results screenshot was not ready; skipped)")

    (out_dir / f"{stem}.json").write_text(json.dumps(result, indent=2) + "\n")
    (out_dir / f"{stem}.md").write_text(report_markdown(result))
    append_summary(out_dir, summary_row(result, stem))

    print(summary_line(result))
    print(f"  saved {out_dir / stem}.md")
    result["file"] = stem
    return result


def searches_counted_once(stats: dict) -> int | None:
    """Monthly searches with each search counted once.

    The tool's totalVolume adds up its phrasings ("roofing conroe", "conroe roofing",
    "roofing in conroe"). Google often lumps such phrasings into one group and gives every one
    of them the group's total, so the same searches get added two or three times. Phrasings
    that show the same number are taken to be one group and counted once; phrasings with
    different numbers are separate searches and are added up."""
    keywords = stats.get("keywords") or []
    if not keywords:
        return stats.get("totalVolume")
    return sum({k.get("volume") or 0 for k in keywords})


def summary_line(result: dict) -> str:
    report = result["report"]
    f, s = report["factors"], report.get("stats") or {}
    volume, tool_volume = searches_counted_once(s), s.get("totalVolume")
    searches = f"{num(volume)} searches/mo" if volume is not None else "searches/mo unknown"
    if tool_volume is not None and volume != tool_volume:
        searches += f" (tool says {num(tool_volume)})"
    if s.get("usedCityFallback"):
        searches += " (wider area)"
    return (f"  {report['overall']}/100, grade {report['grade']}, {searches}  "
            f"(worth {f['ticket']['grade']}, demand {f['demand']['grade']}, "
            f"competition {f['competition']['grade']}, map pack {f['mapPack']['grade']})"
            + ("  [cached]" if result.get("cached") else ""))


def read_batch(path: Path) -> list[tuple[str, str]]:
    rows = []
    with path.open(newline="") as fh:
        for rec in csv.reader(fh):
            if not rec or not rec[0].strip() or rec[0].lstrip().startswith("#"):
                continue
            if rec[0].strip().lower() == "niche":
                continue  # header row
            if len(rec) < 2 or not rec[1].strip():
                print(f"Skipping row without a location: {rec}", file=sys.stderr)
                continue
            # Allow "Livonia, Michigan" without quotes: everything after column 1 is the location.
            rows.append((rec[0].strip(), ", ".join(c.strip() for c in rec[1:] if c.strip())))
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score niches with the Rank Expand Niche Validator.")
    p.add_argument("niche", nargs="?", help='e.g. "bathroom remodel"')
    p.add_argument("location", nargs="?", help='e.g. "Livonia, Michigan"')
    p.add_argument("--batch", type=Path, nargs="?", const=DEFAULT_BATCH, metavar="FILE",
                   help=f"CSV file with niche,location rows (no FILE: {DEFAULT_BATCH.name})")
    p.add_argument("--subniches", action="store_true", help="also pull the members-only sub-niche list")
    p.add_argument("--screenshot", action="store_true", help="also save the Google results screenshot")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"output folder (default: {DEFAULT_OUT})")
    p.add_argument("--delay", type=float, default=3.0, help="seconds to wait between batch searches")
    p.add_argument("--login", action="store_true", help="log in with the access code and save the session")
    args = p.parse_args(argv)

    if args.batch:
        if not args.batch.is_file():
            p.error(f"batch file not found: {args.batch}")
        jobs = read_batch(args.batch)
        if not jobs:
            p.error(f"no searches in {args.batch} (every row is blank or starts with #)")
    elif args.niche and args.location:
        jobs = [(args.niche, args.location)]
    elif args.login:
        jobs = []
    else:
        p.error('give a niche and a location, e.g. "bathroom remodel" "Livonia, Michigan", or --batch FILE')

    client = Client()
    try:
        ensure_member(client)
    except ToolError as e:
        print(f"Login failed: {e}", file=sys.stderr)
        return 2
    if not jobs:
        return 0

    failures = 0
    for i, (niche, location) in enumerate(jobs):
        if i:
            time.sleep(args.delay)
        try:
            run_one(client, niche, location, args.out, args.subniches, args.screenshot)
        except RateLimited as e:
            print(f"Stopped: {e}", file=sys.stderr)
            left = jobs[i:]
            print(f"{len(left)} search(es) not run: " + "; ".join(f"{n} @ {l}" for n, l in left),
                  file=sys.stderr)
            return 3
        except ToolError as e:
            failures += 1
            print(f'  failed "{niche}" @ {location}: {e}', file=sys.stderr)

    if len(jobs) > 1:
        print(f"Done: {len(jobs) - failures} of {len(jobs)} saved. Summary: {args.out / 'summary.csv'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
