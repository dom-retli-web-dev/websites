#!/usr/bin/env python3
"""Find the niches that pay the most AND score well: LeadSmart payouts x Niche Validator scores.

Three steps, each its own command, or all three with `daily`:

  shortlist  LeadSmart export + offers.csv + settings.ini -> queue.csv
             (city x offer pairs worth checking, best value per call first)
  run        checks the next pending queue items with the niche checker, saving each report
             in reports/. Stops cleanly at the tool's daily limit; the next run carries on.
  rank       queue.csv + saved reports -> opportunities.csv, best estimated earnings first

Examples:
  python3 opportunities.py daily
  python3 opportunities.py shortlist
  python3 opportunities.py run --checks 5
  python3 opportunities.py rank
"""

from __future__ import annotations

import argparse
import configparser
import csv
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import leadsmart
import niche_check as nc

HERE = Path(__file__).resolve().parent
SETTINGS_FILE = HERE / "settings.ini"
OFFERS_FILE = HERE / "offers.csv"
QUEUE_FILE = HERE / "queue.csv"
OPPORTUNITIES_FILE = HERE / "opportunities.csv"
REPORTS_DIR = HERE / "reports"
LOCATION_CACHE = HERE / ".cache" / "locations.json"

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
    "PR": "Puerto Rico",
}

PENDING, DONE, NO_LOCATION, FAILED = "pending", "done", "no location", "failed"

QUEUE_FIELDS = [
    "status", "city", "state", "offer", "search_phrase", "pays_on",
    "payout_typical", "payout_max", "value_per_call", "zip_count", "zips",
    "location", "report_file", "checked_at", "note", "key",
]


# ------------------------------------------------------------------- inputs
def load_settings(path: Path = SETTINGS_FILE) -> dict:
    cp = configparser.ConfigParser(inline_comment_prefixes=("#",))
    if not cp.read(path):
        sys.exit(f"Missing {path.name}.")
    s = cp["shortlist"]
    return {
        "min_payout_call": s.getfloat("min_payout_call", 50),
        "min_payout_appointment": s.getfloat("min_payout_appointment", 150),
        "min_zips": s.getint("min_zips", 2),
        "max_zips": s.getint("max_zips", 10),
        "include_zip_only": s.getboolean("include_zip_only", True),
        "states": {x.strip().upper() for x in s.get("states", "").split(",") if x.strip()},
        "max_per_offer": s.getint("max_per_offer", 100),
        "call_rate": cp["estimate"].getfloat("call_rate", 0.03),
        "booking_rate": cp["estimate"].getfloat("booking_rate", 0.33),
        "min_score": cp["rank"].getint("min_score", 70),
        "checks_per_run": cp["run"].getint("checks_per_run", 25),
        "delay_seconds": cp["run"].getfloat("delay_seconds", 3),
    }


def load_offers(path: Path = OFFERS_FILE) -> dict[str, dict]:
    with path.open(newline="") as fh:
        rows = csv.DictReader(line for line in fh if not line.lstrip().startswith("#"))
        return {r["offer"].strip(): {k: (v or "").strip() for k, v in r.items()} for r in rows}


def value_per_call(payout: float, pays_on: str, settings: dict) -> float:
    """What one call is worth: the payout for per-call offers, payout x booking rate otherwise."""
    if pays_on == "call":
        return payout
    return payout * settings["booking_rate"]


def item_key(city: str, state: str, offer: str) -> str:
    return f"{state}|{city}|{offer}".lower()


def read_queue(path: Path = QUEUE_FILE) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def write_queue(items: list[dict], path: Path = QUEUE_FILE) -> None:
    order = {PENDING: 0, DONE: 1, FAILED: 2, NO_LOCATION: 3}
    items.sort(key=lambda i: (order.get(i["status"], 9), -float(i["value_per_call"] or 0)))
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=QUEUE_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(items)
    tmp.replace(path)  # never leave a half-written queue behind


# ---------------------------------------------------------------- shortlist
def shortlist(settings: dict, export: Path | None = None) -> list[dict]:
    export = export or leadsmart.newest_export()
    offers = load_offers()
    rows = leadsmart.load_coverage(export)
    cities = leadsmart.roll_up_cities(rows)

    unknown_offers = sorted({c["offer"] for c in cities} - set(offers))
    if unknown_offers:
        print("Not in offers.csv, so skipped (add them to check them): " + "; ".join(unknown_offers))

    picked, per_offer = [], Counter()
    for c in cities:
        o = offers.get(c["offer"])
        if not o or o.get("include", "yes").lower() == "no" or not o.get("search_phrase"):
            continue
        pays_on = o.get("pays_on", "").lower()
        minimum = settings["min_payout_call"] if pays_on == "call" else settings["min_payout_appointment"]
        if c["payout_typical"] < minimum:
            continue
        zip_only = not c["city"]
        if zip_only:
            if not settings["include_zip_only"]:
                continue
        elif not settings["min_zips"] <= c["zip_count"] <= settings["max_zips"]:
            continue
        if settings["states"] and c["state"].upper() not in settings["states"]:
            continue
        picked.append({
            "status": PENDING,
            "city": c["city"],
            "state": c["state"],
            "offer": c["offer"],
            "search_phrase": o["search_phrase"],
            "pays_on": pays_on or "unknown",
            "payout_typical": c["payout_typical"],
            "payout_max": c["payout_max"],
            "value_per_call": round(value_per_call(c["payout_typical"], pays_on, settings), 2),
            "zip_count": c["zip_count"],
            "zips": c["zips"],
            "key": item_key(c["city"] or "zip " + c["zips"], c["state"], c["offer"]),
        })

    picked.sort(key=lambda i: -i["value_per_call"])
    capped = []
    for item in picked:
        if per_offer[item["offer"]] < settings["max_per_offer"]:
            per_offer[item["offer"]] += 1
            capped.append(item)

    # Merge into the existing queue: checked items keep their results, payouts get refreshed,
    # pending items that no longer qualify drop out, new ones join as pending.
    old = {i["key"]: i for i in read_queue()}
    fresh = {i["key"]: i for i in capped}
    merged = []
    for key, item in fresh.items():
        if key in old and old[key]["status"] != PENDING:
            kept = dict(old[key])
            for f in ("payout_typical", "payout_max", "value_per_call", "zip_count", "zips",
                      "search_phrase", "pays_on"):
                kept[f] = item[f]
            merged.append(kept)
        else:
            merged.append(item)
    for key, item in old.items():
        if key not in fresh and item["status"] != PENDING:
            item["note"] = "not in the latest shortlist"  # kept, since it was already checked
            merged.append(item)
    write_queue(merged)

    new = sum(1 for k in fresh if k not in old)
    pending = sum(1 for i in merged if i["status"] == PENDING)
    print(f"{export.name}: {len(capped):,} city x offer pairs pass the filters in settings.ini "
          f"({new:,} new to the queue).")
    by_type = Counter(i["pays_on"] for i in capped)
    print("  by how they pay: " + ", ".join(f"{k} {v:,}" for k, v in by_type.most_common()))
    print(f"  queue: {pending:,} waiting to be checked, {len(merged) - pending:,} already checked.")
    return merged


# --------------------------------------------------------------------- run
def _norm(name: str) -> str:
    n = name.lower().replace(".", " ").replace("'", "")
    n = re.sub(r"\bsaint\b", "st", n)
    n = re.sub(r"\bmount\b", "mt", n)
    n = re.sub(r"\bfort\b", "ft", n)
    return re.sub(r"[^a-z0-9]", "", n)


def _spellings(city: str) -> list[str]:
    """The city as written plus the spellings Google's location list tends to use."""
    out = [city]
    swaps = [(r"\bSaint\b", "St."), (r"\bSt\.?(?=\s)", "Saint"), (r"\bMt\.?(?=\s)", "Mount"),
             (r"\bFt\.?(?=\s)", "Fort"), (r"\bMc\s+", "Mc")]
    for pattern, repl in swaps:
        alt = re.sub(pattern, repl, city, flags=re.I)
        if alt != city and alt not in out:
            out.append(alt)
    return out


REJECT_TYPES = {"airport", "dma region", "postal code", "state", "country", "county",
                "university", "congressional district"}


def resolve_location(client: nc.Client, item: dict, cache: dict) -> dict | None:
    """Find the niche checker's location for a queue item: the city if Google knows it,
    otherwise one of its zip codes. Results (including misses) are cached."""
    key = f"{item['city']}|{item['state']}" if item["city"] else f"zip|{item['zips']}"
    if key in cache:
        return cache[key]

    state_name = STATE_NAMES.get(item["state"].upper(), "")
    found = None
    if item["city"]:
        for spelling in _spellings(item["city"]):
            query = f"{spelling}, {item['state']}" if item["state"] else spelling
            for loc in _lookup(client, query):
                parts = loc["name"].split(",")
                if (loc.get("type", "").lower() not in REJECT_TYPES
                        and (not state_name or parts[-2:-1] == [state_name])
                        and _norm(parts[0]) == _norm(spelling)):
                    found = loc
                    break
            if found:
                break
    if not found:  # fall back to the zip codes themselves
        for z in item["zips"].split()[:3]:
            for loc in _lookup(client, z):
                parts = loc["name"].split(",")
                if (loc.get("type") == "Postal Code" and parts[0] == z and parts[-1] == "United States"
                        and (not state_name or state_name in parts)):
                    found = loc
                    break
            if found:
                break
    cache[key] = found
    return found


def _lookup(client: nc.Client, query: str) -> list[dict]:
    try:
        return client.locations(query)
    except nc.ToolError:
        return []


def run(settings: dict, checks: int | None = None) -> int:
    items = read_queue()
    if not items:
        print("The queue is empty. Run `shortlist` first.")
        return 0
    pending = [i for i in items if i["status"] == PENDING]
    if not pending:
        print("Nothing waiting in the queue.")
        return 0

    client = nc.Client()
    try:
        nc.ensure_member(client)
    except nc.ToolError as e:
        print(f"Login failed: {e}", file=sys.stderr)
        return 2

    LOCATION_CACHE.parent.mkdir(exist_ok=True)
    cache = json.loads(LOCATION_CACHE.read_text()) if LOCATION_CACHE.exists() else {}
    budget = checks if checks is not None else settings["checks_per_run"]
    done = 0  # niche checks actually run (reports reused from this month don't count)
    status = 0
    try:
        for item in pending:
            if done >= budget:
                break
            label = f"{item['city'] or 'zip ' + item['zips']}, {item['state']}".strip(", ")
            loc = resolve_location(client, item, cache)
            if not loc:
                item["status"], item["note"] = NO_LOCATION, "the niche checker has no location for this city or its zips"
                print(f"Skipped {item['search_phrase']} @ {label}: no matching location in the niche checker")
                write_queue(items)
                continue
            if done:
                time.sleep(settings["delay_seconds"])
            try:
                result = nc.run_one(client, item["search_phrase"], loc["label"], REPORTS_DIR,
                                    False, False, loc=loc, reuse_this_month=True)
                if not result.get("reused"):
                    done += 1
            except nc.RateLimited as e:
                print(f"Stopped: {e}")
                print("The rest stay in the queue for the next run.")
                status = 3
                break
            except nc.ToolError as e:
                item["status"], item["note"] = FAILED, str(e)
                print(f"  failed: {e}", file=sys.stderr)
            else:
                item.update(status=DONE, location=loc["label"], report_file=result["file"],
                            checked_at=result.get("fetchedAt", ""), note="")
            write_queue(items)  # save after every item, so an interrupted run loses nothing
    finally:
        LOCATION_CACHE.write_text(json.dumps(cache, indent=1))

    left = sum(1 for i in items if i["status"] == PENDING)
    print(f"Checked {done} this run. {left:,} still waiting in the queue.")
    return status


# --------------------------------------------------------------------- rank
OPPORTUNITY_FIELDS = [
    "rank", "good_niche", "city", "state", "offer", "pays_on", "payout_typical", "payout_max",
    "value_per_call", "searches_mo", "est_calls_mo", "est_earnings_mo", "niche_score",
    "niche_grade", "worth", "demand", "competition", "map_pack", "map_pack_weakest_reviews",
    "zip_count", "search_phrase", "location", "checked_at", "report",
]


def rank(settings: dict) -> list[dict]:
    rows = []
    for item in read_queue():
        if item["status"] != DONE or not item.get("report_file"):
            continue
        path = REPORTS_DIR / f"{item['report_file']}.json"
        if not path.exists():
            continue
        r = json.loads(path.read_text())["report"]
        s, f = r.get("stats") or {}, r["factors"]
        searches = s.get("totalVolume") or 0
        vpc = float(item["value_per_call"])
        calls = searches * settings["call_rate"]
        rows.append({
            "good_niche": "yes" if r["overall"] >= settings["min_score"] else "no",
            "city": item["city"] or "zip " + item["zips"],
            "state": item["state"],
            "offer": item["offer"],
            "pays_on": item["pays_on"],
            "payout_typical": item["payout_typical"],
            "payout_max": item["payout_max"],
            "value_per_call": vpc,
            "searches_mo": searches,
            "est_calls_mo": round(calls, 1),
            "est_earnings_mo": round(calls * vpc),
            "niche_score": r["overall"],
            "niche_grade": r["grade"],
            "worth": f["ticket"]["grade"],
            "demand": f["demand"]["grade"],
            "competition": f["competition"]["grade"],
            "map_pack": f["mapPack"]["grade"],
            "map_pack_weakest_reviews": s.get("weakestReviews"),
            "zip_count": item["zip_count"],
            "search_phrase": item["search_phrase"],
            "location": item["location"],
            "checked_at": item["checked_at"][:10],
            "report": f"reports/{item['report_file']}.md",
        })
    rows.sort(key=lambda o: (o["good_niche"] != "yes", -o["est_earnings_mo"], -o["niche_score"]))
    for n, o in enumerate(rows, 1):
        o["rank"] = n
    with OPPORTUNITIES_FILE.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=OPPORTUNITY_FIELDS)
        w.writeheader()
        w.writerows(rows)

    good = [o for o in rows if o["good_niche"] == "yes"]
    print(f"{len(rows):,} checked, {len(good):,} scored {settings['min_score']}+ "
          f"-> {OPPORTUNITIES_FILE.name}")
    for o in rows[:10]:
        print(f"  {o['rank']:>3}. ${o['est_earnings_mo']:>6,}/mo est  {o['niche_score']:>3} {o['niche_grade']}  "
              f"{o['offer'][:28]:28} {o['city']}, {o['state']}  "
              f"(${o['value_per_call']:.0f}/call, {o['searches_mo']:,} searches/mo)")
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="LeadSmart payouts x Niche Validator scores.")
    p.add_argument("step", choices=["shortlist", "run", "rank", "daily"])
    p.add_argument("--export", type=Path, help="LeadSmart coverage CSV (default: newest in leadsmart/)")
    p.add_argument("--checks", type=int, help="niche checks this run (default: settings.ini)")
    args = p.parse_args(argv)
    settings = load_settings()

    if args.step in ("shortlist", "daily"):
        shortlist(settings, args.export)
    status = 0
    if args.step in ("run", "daily"):
        status = run(settings, args.checks)
    if args.step in ("rank", "daily"):
        rank(settings)
    return status


if __name__ == "__main__":
    sys.exit(main())
