#!/usr/bin/env python3
"""Find the niches that pay the most AND score well: LeadSmart payouts x Niche Validator scores.

Three steps, each its own command, or all three with `daily` (which first downloads today's
LeadSmart export, unless it is already saved):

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
import town_checks

HERE = Path(__file__).resolve().parent
SETTINGS_FILE = HERE / "settings.ini"
OFFERS_FILE = HERE / "offers.csv"
QUEUE_FILE = HERE / "queue.csv"
OPPORTUNITIES_FILE = HERE / "opportunities.csv"
REPORTS_DIR = HERE / "reports"
LOCATION_CACHE = HERE / ".cache" / "locations.json"
VERIFIED_FILE = HERE / "verify" / "verified.csv"  # towns the nightly payout alert names

STATE_NAMES = town_checks.STATE_NAMES

PENDING, DONE, NO_LOCATION, FAILED = "pending", "done", "no location", "failed"
FAILED_TWICE = "failed twice"  # starts the note of a check that also failed on its retry
# Notes on checked pairs that dropped out of the shortlist; cleared when they come back.
SHORTLIST_NOTES = ("not in the latest shortlist",)

QUEUE_FIELDS = [
    "status", "city", "state", "offer", "search_phrase",
    "payout_typical", "payout_max", "value_per_call", "zip_count", "zips", "population",
    "checked_payout", "checked_zips",  # LeadSmart's payout and zip count when it was checked
    "location", "report_file", "checked_at", "note", "key",
]


# ------------------------------------------------------------------- inputs
def load_settings(path: Path = SETTINGS_FILE) -> dict:
    cp = configparser.ConfigParser(inline_comment_prefixes=("#",))
    if not cp.read(path):
        sys.exit(f"Missing {path.name}.")
    s = cp["shortlist"]
    return {
        "min_payout": s.getfloat("min_payout", 50),
        "min_zips": s.getint("min_zips", 2),
        "max_zips": s.getint("max_zips", 10),
        "include_zip_only": s.getboolean("include_zip_only", True),
        "states": {x.strip().upper() for x in s.get("states", "").split(",") if x.strip()},
        "max_per_offer": s.getint("max_per_offer", 100),
        "call_rate": cp["estimate"].getfloat("call_rate", 0.03),
        "min_score": cp["rank"].getint("min_score", 70),
        "min_payout_change": cp.getfloat("alerts", "min_payout_change", fallback=10) / 100,
        "checks_per_run": cp["run"].getint("checks_per_run", 25),
        "delay_seconds": cp["run"].getfloat("delay_seconds", 3),
    }


def load_offers(path: Path = OFFERS_FILE) -> dict[str, dict]:
    with path.open(newline="") as fh:
        rows = csv.DictReader(line for line in fh if not line.lstrip().startswith("#"))
        return {r["offer"].strip(): {k: (v or "").strip() for k, v in r.items()} for r in rows}


def item_key(city: str, state: str, offer: str) -> str:
    return f"{state}|{city}|{offer}".lower()


def read_queue(path: Path = QUEUE_FILE) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def town_population(zips: str, population: dict[str, int]) -> int:
    """People living in the pair's zips (0 without zipcodes/population.csv)."""
    return sum(population.get(z, 0) for z in zips.split())


def offer_demand(offers: dict[str, dict]) -> dict[str, float]:
    """Each offer's demand from offers.csv (1 when blank or unreadable)."""
    demand = {}
    for name, o in offers.items():
        try:
            demand[name] = float(o.get("demand") or 1)
        except ValueError:
            demand[name] = 1.0
    return demand


def write_queue(items: list[dict], path: Path = QUEUE_FILE) -> None:
    # Most payout x people x demand first: a free stand-in for searches, so the daily checks go
    # to the towns that could earn the most. demand (offers.csv) sends rare jobs such as fire
    # damage further back. Without population data it is payout x demand.
    demand = offer_demand(load_offers()) if OFFERS_FILE.exists() else {}
    order = {PENDING: 0, DONE: 1, FAILED: 2, NO_LOCATION: 3}
    items.sort(key=lambda i: (order.get(i["status"], 9),
                              -float(i["value_per_call"] or 0) * max(int(i.get("population") or 0), 1)
                              * demand.get(i["offer"], 1.0)))
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=QUEUE_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(items)
    tmp.replace(path)  # never leave a half-written queue behind


# ----------------------------------------------------------- payout changes
def describe_change(was: tuple[float, int], now: tuple[float, int], min_change: float) -> str:
    """What changed between two (payout, zip count) pairs in plain words, or "" if nothing much."""
    (pay_was, zips_was), (pay_now, zips_now) = was, now
    if pay_was == pay_now == 0:
        return ""
    if pay_now == 0:
        return f"LeadSmart no longer lists this job here (paid ${pay_was:,.2f})"
    if pay_was == 0:
        return f"LeadSmart lists this job here again, at ${pay_now:,.2f}"
    parts = []
    if abs(pay_now - pay_was) >= pay_was * min_change:
        parts.append(f"payout {'down' if pay_now < pay_was else 'up'}: ${pay_was:,.2f} -> ${pay_now:,.2f}")
    if zips_was != zips_now:
        parts.append(f"zips {'down' if zips_now < zips_was else 'up'}: {zips_was} -> {zips_now}")
    return ", ".join(parts)


def _payout(item: dict) -> tuple[float, int]:
    return float(item["payout_typical"] or 0), int(item["zip_count"] or 0)


def change_since_checked(item: dict, settings: dict) -> str:
    """The flag in opportunities.csv: how LeadSmart's payout moved since the town was checked."""
    if not item.get("checked_payout"):
        return ""
    was = (float(item["checked_payout"]), int(item["checked_zips"] or 0))
    change = describe_change(was, _payout(item), settings["min_payout_change"])
    return f"{change} since {item['checked_at'][:10]}" if change else ""


def alert_changes(before: dict[str, tuple[float, int]], items: list[dict], settings: dict) -> None:
    """Print what changed since the last run: the verified towns by name, the rest as a count."""
    watched = set()
    if VERIFIED_FILE.exists():
        with VERIFIED_FILE.open(newline="") as fh:
            watched = {r["key"] for r in csv.DictReader(fh)}
    named, others = [], 0
    for item in items:
        if item["status"] != DONE or item["key"] not in before:
            continue
        change = describe_change(before[item["key"]], _payout(item), settings["min_payout_change"])
        if change and item["key"] in watched:
            named.append(f"{item['search_phrase']} in {item['city']}, {item['state']}: {change}")
        elif change:
            others += 1
    if named:
        print("  ! LeadSmart changed towns you've verified since the last run:")
        for line in named:
            print(f"      {line}")
    if others:
        print(f"  LeadSmart also changed {others} other checked job + town{'s' if others != 1 else ''} "
              f"(payout_change in {OPPORTUNITIES_FILE.name} compares with when each was checked).")


# ---------------------------------------------------------------- shortlist
def shortlist(settings: dict, export: Path | None = None) -> list[dict]:
    export = export or leadsmart.newest_export()
    offers = load_offers()
    rows = leadsmart.load_coverage(export)
    cities = leadsmart.roll_up_cities(rows)

    unknown_offers = sorted({c["offer"] for c in cities} - set(offers))
    if unknown_offers:
        print("Not in offers.csv, so skipped (add them to check them): " + "; ".join(unknown_offers))

    # Every offer is paid per call (offers.csv), so a call is worth the town's typical payout.
    minimum = settings["min_payout"]
    population = leadsmart.load_population()
    picked, per_offer, listed_now = [], Counter(), {}
    for c in cities:
        o = offers.get(c["offer"])
        if not o or o.get("include", "yes").lower() == "no" or not o.get("search_phrase"):
            continue
        # Every pair LeadSmart lists today, filters or not, so checked pairs that fall out of the
        # shortlist still get today's payout.
        listed_now[item_key(c["city"] or "zip " + c["zips"], c["state"], c["offer"])] = c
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
            "payout_typical": c["payout_typical"],
            "payout_max": c["payout_max"],
            "value_per_call": c["payout_typical"],
            "zip_count": c["zip_count"],
            "zips": c["zips"],
            "population": town_population(c["zips"], population),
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
    before = {k: _payout(i) for k, i in old.items()}  # to say what changed since the last run
    fresh = {i["key"]: i for i in capped}
    merged = []
    for key, item in fresh.items():
        # A pair checked under an older search phrase is checked again with the new one.
        if (key in old and old[key]["status"] != PENDING
                and old[key]["search_phrase"] == item["search_phrase"]):
            kept = dict(old[key])
            for f in ("payout_typical", "payout_max", "value_per_call", "zip_count", "zips",
                      "population", "search_phrase"):
                kept[f] = item[f]
            if kept.get("note", "").startswith(SHORTLIST_NOTES):
                kept["note"] = ""  # back in the shortlist
            merged.append(kept)
        else:
            merged.append(item)
    for key, item in old.items():
        if key not in fresh and item["status"] != PENDING:
            # Kept, since it was already checked, but always at today's payout.
            now = listed_now.get(key)
            if now:
                item.update({
                    "payout_typical": now["payout_typical"], "payout_max": now["payout_max"],
                    "value_per_call": now["payout_typical"],
                    "zip_count": now["zip_count"], "zips": now["zips"],
                    "population": town_population(now["zips"], population),
                })
                item["note"] = (f"{SHORTLIST_NOTES[0]}: below the ${minimum:g} payout minimum now"
                                if now["payout_typical"] < minimum
                                else f"{SHORTLIST_NOTES[0]}: cut by the per-job cap, town size or states in settings.ini")
            else:
                item.update({"payout_typical": 0, "payout_max": 0, "value_per_call": 0})
                item["note"] = f"{SHORTLIST_NOTES[0]}: LeadSmart no longer lists this job here"
            merged.append(item)
    write_queue(merged)

    new = sum(1 for k in fresh if k not in old)
    pending = sum(1 for i in merged if i["status"] == PENDING)
    print(f"{export.name}: {len(capped):,} city x offer pairs pass the filters in settings.ini "
          f"({new:,} new to the queue).")
    print(f"  queue: {pending:,} waiting to be checked, {len(merged) - pending:,} already checked.")
    alert_changes(before, merged, settings)
    return merged


# --------------------------------------------------------------------- run
_norm = town_checks.norm_name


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
    # Checks that failed last time go first and get one retry, so a hiccup in the niche checker
    # doesn't lose a town, and one that always fails doesn't use up a check every day.
    retries = [i for i in items if i["status"] == FAILED
               and not i.get("note", "").startswith((FAILED_TWICE, *SHORTLIST_NOTES))]
    pending = retries + [i for i in items if i["status"] == PENDING]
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
                note = f"{FAILED_TWICE}: {e}" if item["status"] == FAILED else str(e)
                item["status"], item["note"] = FAILED, note
                print(f"  failed: {e}", file=sys.stderr)
            else:
                item.update(status=DONE, location=loc["label"], report_file=result["file"],
                            checked_at=result.get("fetchedAt", ""), note="",
                            checked_payout=item["payout_typical"], checked_zips=item["zip_count"])
            write_queue(items)  # save after every item, so an interrupted run loses nothing
    finally:
        LOCATION_CACHE.write_text(json.dumps(cache, indent=1))

    left = sum(1 for i in items if i["status"] == PENDING)
    print(f"Checked {done} this run. {left:,} still waiting in the queue.")
    return status


# --------------------------------------------------------------------- rank
OPPORTUNITY_FIELDS = [
    "rank", "best_of_both", "city", "state", "offer", "est_earnings_mo",
    "payout_change", "est_calls_mo", "ease", "competition_score", "map_pack_score", "map_pack_weakest_reviews",
    "town_searches_mo", "searches_mo", "tool_searches_mo", "name_share", "shares_name_with",
    "company_name_check", "payout_typical", "payout_max", "value_per_call", "good_niche",
    "niche_score", "niche_grade", "worth", "demand", "competition", "map_pack", "zip_count",
    "search_phrase", "location", "checked_at", "report",
]


def _easier_key(o: dict) -> tuple:
    """Bigger = easier to win: the niche checker's competition and map pack scores, then fewer
    reviews on the weakest business in the map pack."""
    return ((o["competition_score"] + o["map_pack_score"]) / 2, -(o["map_pack_weakest_reviews"] or 0))


def mark_best_of_both(rows: list[dict]) -> None:
    """best_of_both = yes when no other town is at least as easy to win AND earns at least as
    much (and is better at one of them). Towns with no estimated earnings are left out."""
    points = [(_easier_key(o), o["est_earnings_mo"]) for o in rows if o["est_earnings_mo"] > 0]
    for o in rows:
        k, e = _easier_key(o), o["est_earnings_mo"]
        beaten = any(ak >= k and ae >= e and (ak > k or ae > e) for ak, ae in points)
        o["best_of_both"] = "yes" if e > 0 and not beaten else ""


def rank(settings: dict) -> list[dict]:
    """Searches, three ways (each is a column):
      tool_searches_mo  the niche checker's own total, which adds up its phrasings
      searches_mo       each Google group of phrasings counted once
      town_searches_mo  searches_mo x this town's share of its name: what the estimate uses"""
    names = town_checks.NameShares()
    autocomplete = town_checks.Autocomplete()
    rows = []
    for item in read_queue():
        if item["status"] != DONE or not item.get("report_file"):
            continue
        path = REPORTS_DIR / f"{item['report_file']}.json"
        if not path.exists():
            continue
        r = json.loads(path.read_text())["report"]
        s, f = r.get("stats") or {}, r["factors"]
        searches = nc.searches_counted_once(s) or 0
        share, others = names.share(item["city"], item["state"])
        town_searches = round(searches * share) if share is not None else searches
        company = town_checks.company_name_check(s.get("keywords") or [], item["search_phrase"],
                                                 item["state"], autocomplete)
        vpc = float(item["value_per_call"])
        calls = town_searches * settings["call_rate"]
        rows.append({
            "good_niche": "yes" if r["overall"] >= settings["min_score"] else "no",
            "city": item["city"] or "zip " + item["zips"],
            "state": item["state"],
            "offer": item["offer"],
            "payout_typical": item["payout_typical"],
            "payout_max": item["payout_max"],
            "value_per_call": vpc,
            "payout_change": change_since_checked(item, settings),
            "town_searches_mo": town_searches,
            "searches_mo": searches,
            "tool_searches_mo": s.get("totalVolume"),
            "name_share": f"{share:.0%}" if share is not None else "",
            "shares_name_with": town_checks.describe_others(others),
            "est_calls_mo": round(calls, 1),
            "est_earnings_mo": round(calls * vpc),
            "company_name_check": company,
            "niche_score": r["overall"],
            "niche_grade": r["grade"],
            "worth": f["ticket"]["grade"],
            "demand": f["demand"]["grade"],
            "competition": f["competition"]["grade"],
            "map_pack": f["mapPack"]["grade"],
            "competition_score": f["competition"]["score"],
            "map_pack_score": f["mapPack"]["score"],
            "ease": round((f["competition"]["score"] + f["mapPack"]["score"]) / 2),
            "map_pack_weakest_reviews": s.get("weakestReviews"),
            "zip_count": item["zip_count"],
            "search_phrase": item["search_phrase"],
            "location": item["location"],
            "checked_at": item["checked_at"][:10],
            "report": f"reports/{item['report_file']}.md",
        })
    # Most estimated earnings first; equal earnings: easier first. The niche checker's own score
    # (good_niche) is kept for reference but not used: it is partly built from its inflated
    # search count and a fixed value per job.
    rows.sort(key=lambda o: (-o["est_earnings_mo"], tuple(-x for x in _easier_key(o)), -o["niche_score"]))
    mark_best_of_both(rows)
    for n, o in enumerate(rows, 1):
        o["rank"] = n
    with OPPORTUNITIES_FILE.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=OPPORTUNITY_FIELDS)
        w.writeheader()
        w.writerows(rows)
    autocomplete.save()

    print(f"{len(rows):,} checked -> {OPPORTUNITIES_FILE.name}, most estimated earnings first "
          f"(call rate {settings['call_rate']:.0%}).")
    if not names.available:
        print("  Note: no zip list, so towns that share a name aren't adjusted. "
              "Run leadsmart.py --get-zip-database.")
    elif names.basis != "population":
        print("  Name share is by number of zip codes. For population instead: "
              "leadsmart.py --get-population")
    if autocomplete.refused:
        print(f"  Note: Google autocomplete refused a request ({autocomplete.refused}), so some "
              f"company-name checks were skipped. They run again next time.")
    def ease(o: dict) -> str:
        weakest = o["map_pack_weakest_reviews"]
        return f"ease {o['ease']}" + (f" ({weakest} reviews)" if weakest is not None else " (no map pack)")

    for o in rows[:10]:
        searches = f"{o['town_searches_mo']:,} searches/mo"
        if o["name_share"] and o["town_searches_mo"] != o["searches_mo"]:
            searches += (f" = {o['name_share']} of {o['searches_mo']:,}; "
                         f"name shared with {o['shares_name_with']}")
        print(f"  {o['rank']:>3}. ${o['est_earnings_mo']:>6,}/mo est  {ease(o):22} "
              f"{o['offer'][:28]:28} {o['city']}, {o['state']}  (${o['value_per_call']:.0f}/call, {searches})"
              + ("  * best of both" if o["best_of_both"] else ""))
        if o["payout_change"]:
            print(f"         ! LeadSmart {o['payout_change'].removeprefix('LeadSmart ')}")
        if o["company_name_check"]:
            print(f"         ! {o['company_name_check']}. Check Google before building.")
    best = [o for o in rows if o["best_of_both"]]
    if best:
        print("  Best of both (no other town is easier AND earns more):")
        for o in best:
            job = re.sub(r"^Main ", "", o["offer"].split(" - ")[0])
            print(f"     #{o['rank']} {o['city']}, {o['state']} ({job}): "
                  f"${o['est_earnings_mo']:,}/mo est, {ease(o)}")
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="LeadSmart payouts x Niche Validator scores.")
    p.add_argument("step", choices=["shortlist", "run", "rank", "daily"])
    p.add_argument("--export", type=Path, help="LeadSmart coverage CSV (default: newest in leadsmart/)")
    p.add_argument("--checks", type=int, help="niche checks this run (default: settings.ini)")
    p.add_argument("--no-download", action="store_true",
                   help="daily: use the newest export already in leadsmart/ instead of downloading")
    args = p.parse_args(argv)
    settings = load_settings()

    if args.step == "daily" and not args.export and not args.no_download:
        try:
            leadsmart.download_export()
        except Exception as e:  # keep going with the newest file already saved
            print(f"LeadSmart download failed ({e}); using the newest export already saved.")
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
