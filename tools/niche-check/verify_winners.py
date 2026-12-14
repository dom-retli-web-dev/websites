#!/usr/bin/env python3
"""Check the best towns in opportunities.csv the way you would by hand, and say how each looks.

For each town:
  1. Google, searched from inside the town. The results page comes from DataForSEO, about
     0.2 cents a search. Is the map pack still the one the niche checker saw? Who holds the
     top 10: soft spots (directories, national sites, sites under a few years old) or
     long-established local sites (strong)?
  2. LeadSmart: does it still buy this offer in the town's zip codes, and at what payout?
     Also shows the offer's terms as you noted them in offers.csv (terms column). LeadSmart's
     data has no call length, hours or job types, so those need checking with LeadSmart once
     per offer.
  3. Domain names: which name patterns (settings.ini, [verify] domains) are not registered yet,
     from the registries' public lookup (RDAP).
  4. Only with --search-counts: how many people inside the town search Google for the job each
     month (Google Ads counts via DataForSEO, about 9 cents per job + town, once a month),
     including searches without the town's name like "roofer near me". Phrases: settings.ini,
     [search counts].

Writes:
  verify/<offer>__<town>.md   one report per town
  verify/verified.csv         one row per town checked, the newest check, best first

Examples:
  python3 verify_winners.py                       # the top towns, picked by settings.ini [verify]
  python3 verify_winners.py --town "Cypress, TX"  # just this town (repeat --town for more)
  python3 verify_winners.py --town "Everett, WA" --job "water damage"   # just one of its jobs
  python3 verify_winners.py --top 3               # the top 3 instead of max_towns
  python3 verify_winners.py --fresh               # search Google again even if already done today
  python3 verify_winners.py --town "Cypress, TX" --search-counts   # add searches from the town

Google results need a DataForSEO login. Put it in .env next to this script (git ignores it):
  DATAFORSEO_LOGIN=you@example.com
  DATAFORSEO_PASSWORD=the API password from the DataForSEO dashboard, API Access tab
Without one, the LeadSmart and domain checks still run.
"""

from __future__ import annotations

import argparse
import base64
import configparser
import csv
import http.client
import json
import os
import re
import statistics
import sys
import time
from datetime import date, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import leadsmart
import opportunities as opp

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "verify"
SUMMARY_FILE = OUT_DIR / "verified.csv"
CACHE_DIR = HERE / ".cache"
SERP_CACHE = CACHE_DIR / "serp"
AGE_CACHE = CACHE_DIR / "domain-ages.json"
BOOTSTRAP_CACHE = CACHE_DIR / "rdap-servers.json"
ENV_FILE = HERE / ".env"

SERP_URL = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
SERP_PRICE = 0.002  # per search, DataForSEO list price, Dec 2026
# Google Ads monthly search counts by location. Priced per lookup, up to 1,000 phrases each.
COUNTS_URL = "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live"
COUNTS_PRICE = 0.09
COUNTS_MIN_GAP = 5.5  # seconds between lookups: DataForSEO allows 12 a minute
COUNTS_CACHE = CACHE_DIR / "search-counts"
# IANA's list of which registry answers lookups for which ending (.com, .org, ...).
RDAP_BOOTSTRAP_URL = "https://data.iana.org/rdap/dns.json"
RDAP_FALLBACK = {"com": "https://rdap.verisign.com/com/v1/", "net": "https://rdap.verisign.com/net/v1/"}
USER_AGENT = "niche-check-script/1.0"

# Sites in the top 10 that are lists of businesses, national brands or general media rather than
# a local company's own site. A top 10 full of these means Google has few good local pages: soft
# spots. Add your own with settings.ini, [verify] extra_directories.
DIRECTORIES = {
    # review sites and lead marketplaces
    "yelp.com", "angi.com", "angieslist.com", "homeadvisor.com", "thumbtack.com", "houzz.com",
    "porch.com", "bark.com", "networx.com", "homeguide.com", "fixr.com", "modernize.com",
    "craftjack.com", "buildzoom.com", "expertise.com", "threebestrated.com", "bestprosintown.com",
    "bestpickreports.com", "upcity.com", "trustedpros.com", "homeyou.com", "improvenet.com",
    "nextdoor.com", "bbb.org", "yellowpages.com", "superpages.com", "manta.com",
    "chamberofcommerce.com", "mapquest.com", "local.com", "citysearch.com", "merchantcircle.com",
    "birdeye.com", "hotfrog.com", "dexknows.com", "showmelocal.com", "brownbook.net",
    "cylex.us.com", "consumeraffairs.com", "trustpilot.com", "angieslist.net",
    # search engines, social sites and forums
    "google.com", "bing.com", "yahoo.com", "apple.com", "facebook.com", "instagram.com",
    "linkedin.com", "youtube.com", "reddit.com", "quora.com", "tiktok.com", "x.com",
    "twitter.com", "pinterest.com",
    # manufacturers' contractor finders
    "gaf.com", "owenscorning.com", "certainteed.com", "iko.com", "atlasroofing.com",
    "malarkeyroofing.com", "carrier.com", "trane.com", "lennox.com", "kohler.com",
    # national stores and home improvement media
    "homedepot.com", "lowes.com", "forbes.com", "thisoldhouse.com", "bobvila.com",
    "todayshomeowner.com", "familyhandyman.com", "bhg.com", "hgtv.com",
    # seen in results: business lists, "best of" sites, national lead sites
    "contractorgateway.com", "reverbico.com", "qualitybusinessawards.com", "trysmallbiz.com",
    "cladsiding.com", "roofrightnow.com",
}
# Website builders' free addresses (someone.weebly.com): small sites, easy to beat, whatever the
# builder's own age. Counted as young.
HOSTED_SITES = {
    "weebly.com", "wixsite.com", "wix.com", "squarespace.com", "godaddysites.com", "wordpress.com",
    "blogspot.com", "business.site", "square.site", "webflow.io", "carrd.co", "mystrikingly.com",
    "jimdosite.com", "site123.me", "yolasite.com", "ueniweb.com", "netlify.app", "vercel.app",
}
# Titles of "best of" lists rather than a company's own page: "Top 10 Roofers in ...",
# "The Best Roofing in ...", "Find Roofing in ...". Counted as directories.
LIST_TITLE = re.compile(r"^(the\s+)?(\d+\s+)?best\b|\btop\s+\d+\b|\btop[- ]rated\b|^find\b|^top\b", re.I)
# Neither soft nor strong: government, schools, encyclopedias.
OTHER_SITES = {"wikipedia.org", "wikimedia.org"}
OTHER_ENDINGS = (".gov", ".edu", ".mil", ".us")
TWO_PART_ENDINGS = {"co.uk", "org.uk", "com.au", "co.nz", "co.za", "com.mx", "us.com"}

VERDICT_ORDER = {"looks good": 0, "mixed": 1, "tough": 2, "not checked": 3}

SUMMARY_FIELDS = [
    "verdict", "city", "state", "offer", "est_earnings_mo", "ease",
    "searches_from_town_mo", "est_earnings_from_town_mo",
    "map_pack_weakest_now", "map_pack_weakest_before", "map_pack_changes",
    "soft_spots", "directories", "young_sites", "strong_sites", "middle_sites", "unknown_age_sites",
    "ads_on_page", "local_services_ads", "leadsmart_payout_now", "leadsmart_zips_now",
    "free_domains", "search", "checked_at", "report", "key",
]


# ------------------------------------------------------------------ settings
def load_settings(path: Path = opp.SETTINGS_FILE) -> dict:
    cp = configparser.ConfigParser(inline_comment_prefixes=("#",), interpolation=None)
    cp.read(path)
    if not cp.has_section("verify"):
        cp.add_section("verify")
    s = cp["verify"]

    def listed(name: str, default: str) -> list[str]:
        return [x.strip().lower() for x in s.get(name, default).split(",") if x.strip()]

    return {
        "max_towns": s.getint("max_towns", 10),
        "min_ease": s.getfloat("min_ease", 80),
        "min_earnings": s.getfloat("min_earnings", 200),
        "skip_company_names": s.getboolean("skip_company_names", True),
        "search": s.get("search", "{phrase} {town} {st}"),
        "map_pack_max_reviews": s.getint("map_pack_max_reviews", 30),
        "young_years": s.getfloat("young_years", 3),
        "old_years": s.getfloat("old_years", 10),
        "min_soft_spots": s.getint("min_soft_spots", 3),
        "domains": listed("domains", "{town}{job}.com, {town}{job}pros.com, {town}{job}co.com"),
        "extra_directories": set(listed("extra_directories", "")),
        **count_settings(cp),
        "call_rate": opp.load_settings(path)["call_rate"],
    }


DEFAULT_COUNT_PHRASES = ("{phrase}, {phrase} near me, {phrase} company, {phrase} companies near me, "
                         "{phrase} contractor, {phrase} {town}, {town} {phrase}")


def count_settings(cp: configparser.ConfigParser) -> dict:
    """[search counts]: phrases for every job, plus extra phrases per job (keyed by its search
    phrase from offers.csv)."""
    sc = cp["search counts"] if cp.has_section("search counts") else {}
    split = lambda v: [x.strip().lower() for x in v.split(",") if x.strip()]
    return {"count_phrases": split(sc.get("phrases", DEFAULT_COUNT_PHRASES)),
            "count_extra": {k.lower(): split(v) for k, v in sc.items() if k != "phrases"}}


def load_login(path: Path = ENV_FILE) -> tuple[str, str] | None:
    """DataForSEO login from the environment, else from .env (KEY=value lines)."""
    found = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                found[key.strip()] = value.strip().strip("'\"")
    login = os.environ.get("DATAFORSEO_LOGIN") or found.get("DATAFORSEO_LOGIN")
    password = os.environ.get("DATAFORSEO_PASSWORD") or found.get("DATAFORSEO_PASSWORD")
    return (login, password) if login and password else None


# ------------------------------------------------------------------ which towns
def pick_towns(settings: dict, towns: list[str], top: int | None, job: str | None = None) -> list[dict]:
    if not opp.OPPORTUNITIES_FILE.exists():
        sys.exit("No opportunities.csv yet. Run `python3 opportunities.py rank` first.")
    with opp.OPPORTUNITIES_FILE.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    if job:
        rows = [r for r in rows if r["search_phrase"].lower() == job.strip().lower()]

    if towns:
        picked = []
        for wanted in towns:
            city, _, state = (p.strip().lower() for p in wanted.partition(","))
            hits = [r for r in rows if r["city"].lower() == city
                    and (not state or r["state"].lower() == state)]
            if not hits:
                print(f"Not in opportunities.csv, so skipped: {wanted}")
            picked += [r for r in hits if r not in picked]
        return picked

    good = [r for r in rows
            if float(r["ease"] or 0) >= settings["min_ease"]
            and float(r["est_earnings_mo"] or 0) >= settings["min_earnings"]
            and not (settings["skip_company_names"] and r.get("company_name_check"))]
    good.sort(key=lambda r: -float(r["est_earnings_mo"] or 0))
    return good[: top or settings["max_towns"]]


# ------------------------------------------------------------------ domains (RDAP)
def registrable(host: str) -> str:
    """'www.houston.example.com' -> 'example.com'."""
    host = host.lower().strip().strip(".")
    host = host[4:] if host.startswith("www.") else host
    parts = host.split(".")
    if len(parts) > 2 and ".".join(parts[-2:]) in TWO_PART_ENDINGS:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _get_json(url: str, headers: dict | None = None, timeout: float = 10):
    req = Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


class Rdap:
    """Asks a domain's registry whether it is registered, and since when."""

    def __init__(self) -> None:
        self.servers = self._servers()
        self.dead: set[str] = set()  # registry addresses that didn't answer this run
        self.ages: dict[str, str] = json.loads(AGE_CACHE.read_text()) if AGE_CACHE.exists() else {}

    @staticmethod
    def _servers() -> dict[str, str]:
        servers = dict(RDAP_FALLBACK)
        data = None
        fresh = BOOTSTRAP_CACHE.exists() and time.time() - BOOTSTRAP_CACHE.stat().st_mtime < 30 * 86400
        if fresh:
            data = json.loads(BOOTSTRAP_CACHE.read_text())
        else:
            try:
                data = _get_json(RDAP_BOOTSTRAP_URL)
                BOOTSTRAP_CACHE.parent.mkdir(parents=True, exist_ok=True)
                BOOTSTRAP_CACHE.write_text(json.dumps(data))
            except (HTTPError, URLError, TimeoutError, ConnectionError, ValueError):
                if BOOTSTRAP_CACHE.exists():  # stale beats nothing
                    data = json.loads(BOOTSTRAP_CACHE.read_text())
        for endings, urls in (data or {}).get("services", []):
            url = next((u for u in urls if u.startswith("https")), urls[0] if urls else None)
            for ending in endings:
                if url:
                    servers[ending.lower()] = url
        return servers

    def lookup(self, domain: str) -> tuple[str, date | None]:
        """('taken', registration date or None), ('free', None) or ('unknown', None)."""
        base = self.servers.get(domain.rsplit(".", 1)[-1])
        if not base or base in self.dead:
            return "unknown", None
        time.sleep(0.25)  # be gentle with the registries
        try:
            data = _get_json(base.rstrip("/") + "/domain/" + domain, {"Accept": "application/rdap+json"})
        except HTTPError as e:
            return ("free", None) if e.code == 404 else ("unknown", None)
        except (URLError, TimeoutError, ConnectionError):
            self.dead.add(base)
            return "unknown", None
        except ValueError:
            return "unknown", None
        for event in data.get("events", []):
            if event.get("eventAction") == "registration" and event.get("eventDate"):
                try:
                    return "taken", date.fromisoformat(event["eventDate"][:10])
                except ValueError:
                    break
        return "taken", None

    def registered(self, domain: str) -> date | None:
        """When a site's domain was registered (remembered between runs)."""
        if domain in self.ages:
            return date.fromisoformat(self.ages[domain]) if self.ages[domain] else None
        status, when = self.lookup(domain)
        if status != "unknown":  # don't remember failures; try again next run
            self.ages[domain] = when.isoformat() if when else ""
        return when

    def save(self) -> None:
        AGE_CACHE.parent.mkdir(parents=True, exist_ok=True)
        AGE_CACHE.write_text(json.dumps(self.ages, indent=1, sort_keys=True))


def candidate_domains(patterns: list[str], city: str, state: str, phrase: str) -> list[str]:
    town = re.sub(r"[^a-z0-9]", "", city.lower())
    job = re.sub(r"[^a-z0-9]", "", phrase.lower())
    out = []
    for pattern in patterns:
        name = pattern.format(town=town, job=job, st=state.lower())
        if name not in out:
            out.append(name)
    return out


# ------------------------------------------------------------------ Google (DataForSEO)
class SerpError(Exception):
    def __init__(self, message: str, stop: bool = False) -> None:
        super().__init__(message)
        self.stop = stop  # no point trying the next town (login, money)


class Serp:
    """DataForSEO: Google's results page, and Google Ads search counts. One login for both."""

    def __init__(self, login: str, password: str) -> None:
        token = base64.b64encode(f"{login}:{password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json",
                        "User-Agent": USER_AGENT}
        self.spent = 0.0
        self.searches = 0
        self.count_lookups = 0
        self.lost = 0        # answers cut off on the way: likely charged, but no cost came back
        self.lost_cost = 0.0  # what those likely cost, at list price
        self._last_counts = 0.0

    def _post(self, url: str, task: dict, what: str, price: float, tries: int) -> dict:
        """Send one task; return DataForSEO's task (its status is 20000 or 40102, no results)."""
        body = json.dumps([task]).encode()
        for attempt in range(1, tries + 1):
            try:
                with urlopen(Request(url, data=body, headers=self.headers), timeout=120) as resp:
                    data = json.load(resp)
                break
            except HTTPError as e:
                try:
                    data = json.load(e)  # DataForSEO explains errors in the body
                    break
                except ValueError:
                    raise SerpError(f"DataForSEO answered HTTP {e.code}", stop=e.code in (401, 402, 403))
            except (http.client.IncompleteRead, ConnectionResetError, ValueError) as e:
                # The answer was cut off on the way. DataForSEO has likely charged already, so
                # each retry costs another lookup.
                self.lost += 1
                self.lost_cost += price
                if attempt == tries:
                    raise SerpError(f"DataForSEO's {what} answer was cut off {tries} times ({type(e).__name__})")
                print(f"  (DataForSEO's {what} answer was cut off; asking again, try {attempt + 1} of {tries})")
                time.sleep(2 * attempt)
            except (URLError, TimeoutError, ConnectionError) as e:
                raise SerpError(f"could not reach DataForSEO ({e})", stop=True)

        if data.get("status_code") == 40100:
            raise SerpError("DataForSEO didn't accept the login in .env. Use the API password from "
                            "https://app.dataforseo.com/api-access, not the account password", stop=True)
        if data.get("status_code") != 20000:
            raise SerpError(f"DataForSEO: {data.get('status_code')} {data.get('status_message')}", stop=True)
        result = (data.get("tasks") or [{}])[0]
        self.spent += float(result.get("cost") or 0)
        code = result.get("status_code")
        if code not in (20000, 40102):  # 40102 = no results
            # 401xx = login or account, 402xx = money and limits: stop. Anything else: this one only.
            raise SerpError(f"DataForSEO: {code} {result.get('status_message')}",
                            stop=str(code).startswith(("401", "402")))
        return result

    def search(self, keyword: str, location_code: int) -> dict:
        """Google's first results page for keyword, searched from inside location_code."""
        task = self._post(SERP_URL, {"keyword": keyword, "location_code": location_code,
                                     "language_code": "en", "device": "desktop", "depth": 10},
                          "Google results", SERP_PRICE, tries=3)
        self.searches += 1
        if task.get("status_code") == 40102:
            return {"items": []}
        return (task.get("result") or [{}])[0] or {"items": []}

    def counts(self, phrases: list[str], location_code: int) -> list[dict]:
        """Google Ads monthly searches for each phrase, by people inside location_code."""
        wait = COUNTS_MIN_GAP - (time.time() - self._last_counts)  # DataForSEO allows 12 a minute
        if wait > 0:
            time.sleep(wait)
        self._last_counts = time.time()
        task = self._post(COUNTS_URL, {"keywords": phrases, "location_code": location_code,
                                       "language_code": "en"},
                          "search count", COUNTS_PRICE, tries=1)  # 9 cents a try: rerun by hand
        self.count_lookups += 1
        return task.get("result") or []


def google_results(serp: Serp | None, keyword: str, location_code: int, slug: str,
                   fresh: bool) -> tuple[dict | None, bool]:
    """(the results page, whether it came from today's cache). One paid search per town per
    day at most, unless fresh."""
    cache = SERP_CACHE / f"{slug}__{date.today().isoformat()}.json"
    if cache.exists() and not fresh:
        saved = json.loads(cache.read_text())
        if saved.get("keyword") == keyword:
            return saved["result"], True
    if serp is None:
        return None, False
    result = serp.search(keyword, location_code)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"keyword": keyword, "result": result}))
    return result, False


def real_site(item: dict) -> tuple[str, str]:
    """(the result's own site, the address as Google shows it). DataForSEO often gives every
    link as a Google redirect (google.com/goto?url=...); the breadcrumb under the title
    ("https://www.yelp.com › Roofing") still names the real site."""
    domain, url, crumb = item.get("domain") or "", item.get("url") or "", item.get("breadcrumb") or ""
    if crumb and (not domain or "/goto?" in url):
        first = crumb.split("\u203a")[0].strip()
        host = urlparse(first if "://" in first else "https://" + first).hostname or ""
        if host:
            return host, crumb
    return domain, crumb or url


def parse_results(result: dict) -> dict:
    pack, organic, ads, local_services = [], [], 0, False
    for item in result.get("items") or []:
        kind = item.get("type")
        if kind == "local_pack":
            rating = item.get("rating") or {}
            pack.append({"title": item.get("title") or "", "rating": rating.get("value"),
                         "reviews": int(rating.get("votes_count") or 0),
                         "website": bool(item.get("url") or item.get("domain")),
                         "paid": bool(item.get("is_paid"))})
        elif kind == "organic":
            site, shown = real_site(item)
            organic.append({"rank": item.get("rank_group"), "domain": site, "shown": shown,
                            "title": item.get("title") or ""})
        elif kind == "paid":
            ads += 1
        elif kind == "local_services":
            local_services = True
    return {"pack": pack, "organic": organic[:10], "ads": ads, "local_services": local_services,
            "check_url": result.get("check_url") or ""}


# ------------------------------------------------------------------ searches from the town
def phrases_for(row: dict, settings: dict) -> list[str]:
    fill = {"phrase": row["search_phrase"].lower(), "town": row["city"].lower(), "st": row["state"].lower()}
    out = []
    for template in settings["count_phrases"] + settings["count_extra"].get(row["search_phrase"].lower(), []):
        phrase = " ".join(template.format(**fill).split())
        if phrase and phrase not in out:
            out.append(phrase)
    return out


def town_search_counts(serp: Serp | None, phrases: list[str], location_code: int, slug: str,
                       fresh: bool) -> tuple[list | None, bool]:
    """(Google Ads counts per phrase, whether from cache). Google updates them once a month, so
    one paid lookup per job + town a month at most, unless fresh."""
    cache = COUNTS_CACHE / f"{slug}__{date.today():%Y-%m}.json"
    if cache.exists() and not fresh:
        saved = json.loads(cache.read_text())
        if saved.get("phrases") == phrases:
            return saved["result"], True
    if serp is None:
        return None, False
    result = serp.counts(phrases, location_code)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"phrases": phrases, "location_code": location_code, "result": result}))
    return result, False


def count_once(result: list[dict], phrases: list[str]) -> dict:
    """Add up the phrases' monthly searches. Google lumps similar phrases (roofer / roofers) into
    one group and gives each the group's number, so a number seen before, with the same month by
    month history, is counted once."""
    by_phrase = {(r.get("keyword") or "").lower(): r for r in result}
    rows, seen = [], {}
    for phrase in phrases:
        r = by_phrase.get(phrase) or {}
        volume = r.get("search_volume")
        entry = {"phrase": phrase, "searches": volume, "cpc": r.get("cpc"), "counted": False, "note": ""}
        if volume is None:
            entry["note"] = "no data"
        else:
            history = tuple((m.get("year"), m.get("month"), m.get("search_volume"))
                            for m in r.get("monthly_searches") or [])
            group = (volume, history)
            if volume > 0 and group in seen:
                entry["note"] = f'same group as "{seen[group]}", counted once'
            else:
                seen.setdefault(group, phrase)
                entry["counted"] = True
        rows.append(entry)
    return {"rows": rows, "total": sum(e["searches"] for e in rows if e["counted"]),
            "with_data": sum(1 for e in rows if e["searches"] is not None)}


# ------------------------------------------------------------------ judging
def _name(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def compare_pack(before: list[dict], now: list[dict]) -> list[str]:
    """What changed in the map pack since the niche checker looked. Empty = the same businesses."""
    old = {_name(b["title"]): b for b in before}
    new = {_name(b["title"]): b for b in now}
    changes = [f"{b['title']} joined ({b['reviews']} reviews)" for k, b in new.items() if k not in old]
    changes += [f"{b['title']} dropped out" for k, b in old.items() if k not in new]
    return changes


def classify(result: dict, rdap: Rdap, settings: dict, town: str, today: date) -> dict:
    host = result["domain"].lower().removeprefix("www.")
    domain = registrable(host)
    out = {**result, "site": domain, "registered": None, "why": "",
           "town_in_name": town in host.replace("-", "")}
    if domain in DIRECTORIES or domain in settings["extra_directories"]:
        out["kind"] = "directory"
    elif domain in OTHER_SITES or domain.endswith(OTHER_ENDINGS):
        out["kind"] = "other"
    elif domain in HOSTED_SITES and host != domain:
        out["kind"], out["site"], out["why"] = "young", host, "free-hosted site"
    elif LIST_TITLE.search(result["title"]):
        out["kind"], out["why"] = "directory", "list page"
    else:
        when = rdap.registered(domain)
        out["registered"] = when
        if when is None:
            out["kind"] = "age unknown"
        else:
            years = (today - when).days / 365.25
            out["kind"] = ("young" if years < settings["young_years"]
                           else "strong" if years >= settings["old_years"] else "middle")
    return out


def verdict(pack: list[dict] | None, soft: int, settings: dict) -> str:
    if pack is None:
        return "not checked"
    weakest = min((b["reviews"] for b in pack), default=None)
    map_open = weakest is not None and weakest <= settings["map_pack_max_reviews"]
    enough_soft = soft >= settings["min_soft_spots"]
    if map_open and enough_soft:
        return "looks good"
    if not map_open and not enough_soft:
        return "tough"
    return "mixed"


# ------------------------------------------------------------------ LeadSmart
def queue_item(row: dict) -> dict:
    """The town's row in queue.csv: its zips, and LeadSmart's payout and zip count when checked."""
    key = opp.item_key(row["city"], row["state"], row["offer"])
    return next((i for i in opp.read_queue() if i["key"] == key), {})


def leadsmart_now(rows: list[dict]) -> tuple[str, dict]:
    """(export date, {(offer, zip): payout}) for the offers and zips of the towns being checked."""
    export = leadsmart.newest_export()
    wanted = {(r["offer"], z) for r in rows for z in r["zips"]}
    found = {}
    with export.open(newline="", encoding="utf-8-sig") as fh:
        for rec in csv.DictReader(fh):
            key = (leadsmart.clean_offer_name(rec["ringba_offer_name"]), rec["zip"].strip())
            if key in wanted:
                found[key] = leadsmart.parse_payout(rec["top_payout"])[0]
    return export.stem.replace("coverage-", ""), found


# ------------------------------------------------------------------ one town
def check_town(row: dict, serp: Serp | None, rdap: Rdap, settings: dict, offers: dict,
               export_date: str, payouts: dict, fresh: bool, today: date, want_counts: bool) -> dict:
    report_md = HERE / row["report"]
    slug = report_md.stem
    niche = json.loads(report_md.with_suffix(".json").read_text())["report"]
    town = re.sub(r"[^a-z0-9]", "", row["city"].lower())
    keyword = settings["search"].format(phrase=row["search_phrase"], town=row["city"].lower(),
                                        st=row["state"].lower())
    t = {"row": row, "slug": slug, "keyword": keyword,
         "location": niche.get("locationName", "").replace(",", ", "),
         "pack_before": niche["stats"].get("packBusinesses") or [], "error": "", "cached": False}

    # 1. Google
    t["results"] = None
    try:
        page, t["cached"] = google_results(serp, keyword, int(niche["locationCode"]), slug, fresh)
        t["results"] = parse_results(page) if page is not None else None
    except SerpError as e:
        t["error"] = str(e)
        if e.stop:
            raise
    organic = [classify(o, rdap, settings, town, today) for o in (t["results"] or {}).get("organic", [])]
    t["organic"] = organic
    count = lambda kind: sum(1 for o in organic if o["kind"] == kind)
    t["counts"] = {k: count(k) for k in ("directory", "young", "strong", "middle", "age unknown", "other")}
    t["soft"] = t["counts"]["directory"] + t["counts"]["young"]
    pack = [b for b in t["results"]["pack"] if not b["paid"]] if t["results"] else None
    t["pack"] = pack
    t["pack_changes"] = compare_pack(t["pack_before"], pack) if pack is not None else []
    t["verdict"] = verdict(pack, t["soft"], settings)

    # 2. LeadSmart, today: every estimate below uses this payout, not the one when ranked
    zips = row["zips"]
    now = [p for z in zips if (p := payouts.get((row["offer"], z))) is not None]
    typical = round(statistics.median(now), 2) if now else (0.0 if zips else None)
    t["leadsmart"] = {"export": export_date, "zips_now": len(now),
                      "zips_before": max(len(zips), row["checked_zips"]),
                      "payout_now": typical, "payout_min": min(now, default=None),
                      "payout_max": max(now, default=None),
                      "payout_before": row["checked_payout"],
                      "terms": offers.get(row["offer"], {}).get("terms", "")}
    # No zips on file for the town: today's payout is unknown, so keep the ranked one.
    t["value_per_call"] = typical if typical is not None else float(row["value_per_call"] or 0)
    t["est_now"] = float(row["town_searches_mo"] or 0) * settings["call_rate"] * t["value_per_call"]

    # 3. Searches from inside the town (only when asked: it costs more than the rest together)
    t["town_counts"], t["counts_error"] = None, ""
    phrases = phrases_for(row, settings)
    if not want_counts:  # still show this month's numbers if they were looked up already (free)
        found, _ = town_search_counts(None, phrases, int(niche["locationCode"]), slug, False)
        if found is not None:
            t["town_counts"] = count_once(found, phrases)
            t["town_counts"]["est"] = (t["town_counts"]["total"] * settings["call_rate"]
                                       * t["value_per_call"])
    if want_counts:
        try:
            found, _ = town_search_counts(serp, phrases, int(niche["locationCode"]), slug, fresh)
            if found is not None:
                t["town_counts"] = count_once(found, phrases)
                t["town_counts"]["est"] = (t["town_counts"]["total"] * settings["call_rate"]
                                           * t["value_per_call"])
            else:
                t["counts_error"] = t["error"] or "no DataForSEO login"
        except SerpError as e:
            t["counts_error"] = str(e)
            if e.stop:
                raise

    # 4. Domain names
    t["domains"] = [(d, rdap.lookup(d)[0]) for d in
                    candidate_domains(settings["domains"], row["city"], row["state"], row["search_phrase"])]
    return t


# ------------------------------------------------------------------ writing
def _money(x) -> str:
    return f"${x:,.2f}" if x is not None else "?"


def _n(count: int, word: str, plural: str | None = None) -> str:
    return f"{count} {word if count == 1 else plural or word + 's'}"


def _show(path: Path) -> str:
    try:
        return str(path.relative_to(HERE))
    except ValueError:
        return str(path)


def summary_lines(t: dict, settings: dict) -> dict:
    """Short plain-language lines shared by the screen and the report."""
    row, ls = t["row"], t["leadsmart"]
    lines = {}
    if t["pack"] is None:
        lines["map"] = f"not checked ({t['error']})" if t["error"] else "not checked"
        lines["top10"] = "not checked"
    else:
        if t["pack"]:
            weakest = min(t["pack"], key=lambda b: b["reviews"])
            state = "open" if weakest["reviews"] <= settings["map_pack_max_reviews"] else "closed"
            lines["map"] = f"{state}: weakest is {weakest['title']}, {weakest['reviews']} reviews"
        else:
            lines["map"] = "no map pack on the page"
        lines["map"] += ("; changed since the niche check: " + "; ".join(t["pack_changes"])
                         if t["pack_changes"] else "; same businesses as the niche check")
        c = t["counts"]
        parts = [f"{_n(t['soft'], 'soft spot')} ({_n(c['directory'], 'directory', 'directories')}, "
                 f"{_n(c['young'], 'young site')})", f"{c['strong']} strong", f"{c['middle']} in between"]
        parts += [f"{c['age unknown']} age unknown"] if c["age unknown"] else []
        parts += [f"{c['other']} other"] if c["other"] else []
        lines["top10"] = f"{len(t['organic'])} results: " + ", ".join(parts)
        extras = []
        if t["results"]["ads"]:
            extras.append(_n(t["results"]["ads"], "ad"))
        if t["results"]["local_services"]:
            extras.append("Google Guaranteed ads")
        lines["ads"] = ", ".join(extras) or "none"

    tc = t.get("town_counts")
    if tc:
        lines["town_counts"] = (f"{tc['total']:,}/mo from inside the town ({tc['with_data']} of "
                                f"{len(tc['rows'])} phrases had data) -> est. ${tc['est']:,.0f}/mo")
    elif t.get("counts_error"):
        lines["town_counts"] = f"not checked ({t['counts_error']})"

    if ls["zips_now"] == 0:
        lines["leadsmart"] = f"no longer lists this offer in the town's zips (export {ls['export']})"
    else:
        spread = (f"{_money(ls['payout_min'])}-{_money(ls['payout_max'])}, typical {_money(ls['payout_now'])}"
                  if ls["payout_min"] != ls["payout_max"] else _money(ls["payout_now"]))
        lines["leadsmart"] = (f"{spread} per call in {ls['zips_now']} of "
                              f"{ls['zips_before']} zips (export {ls['export']})")
        if ls["payout_now"] is not None and abs(ls["payout_now"] - ls["payout_before"]) > 0.005:
            lines["leadsmart"] += f"; was {_money(ls['payout_before'])} when checked"
    lines["terms"] = ls["terms"] or ("not noted yet: ask LeadSmart about minimum call length, hours and "
                                     "repair vs replacement, then note them in offers.csv (terms column)")
    free = [d for d, s in t["domains"] if s == "free"]
    unknown = [d for d, s in t["domains"] if s == "unknown"]
    lines["domains"] = ", ".join(free) if free else "none of the patterns are free"
    if unknown:
        lines["domains"] += f" (couldn't check {len(unknown)})"
    return lines


def write_report(t: dict, settings: dict, today: date) -> Path:
    row, lines = t["row"], summary_lines(t, settings)
    job = row["search_phrase"]
    out = [f"# {job.capitalize()} in {row['city']}, {row['state']}: {t['verdict']}", "",
           f"_Checked {today.isoformat()}. Niche check from {row['checked_at']}. Google search "
           f"\"{t['keyword']}\" from {t['location'] or 'the town'}, desktop._", "",
           "| | |", "| --- | --- |",
           f"| Estimate | ${t['est_now']:,.0f}/mo from the niche checker's "
           f"{int(float(row['town_searches_mo'] or 0)):,} searches/mo at today's "
           f"${t['value_per_call']:,.2f} per call, ease {row['ease']} |"]
    if lines.get("town_counts"):
        out.append(f"| Searches from inside the town | {lines['town_counts']} |")
    out += [
           f"| Map pack | {lines['map']} |",
           f"| Top 10 | {lines['top10']} |"]
    if t["results"]:
        out.append(f"| Ads | {lines['ads']} |")
    out += [f"| LeadSmart | {lines['leadsmart']} |",
            f"| Offer terms | {lines['terms']} |",
            f"| Free domains | {lines['domains']} |", ""]

    if t["pack"] is not None:
        before = {_name(b["title"]): b for b in t["pack_before"]}
        out += ["## Map pack now", "", f"| Business | Rating | Reviews | Website | On {row['checked_at']} |",
                "| --- | ---: | ---: | --- | --- |"]
        for b in t["pack"]:
            old = before.get(_name(b["title"]))
            then = f"{old.get('reviews', '?')} reviews" if old else "not in the pack"
            out.append(f"| {b['title']} | {b['rating'] or ''} | {b['reviews']} | "
                       f"{'yes' if b['website'] else 'no'} | {then} |")
        out += ["", "## Top 10", "",
                f"Soft spots: directories and \"best of\" list pages, national sites, free-hosted "
                f"sites (someone.weebly.com), and sites registered under {settings['young_years']:g} "
                f"years ago. Strong: local sites registered {settings['old_years']:g}+ years ago.", "",
                "| # | Site | What it is | Registered | Town in the name | Page title | Address shown |",
                "| ---: | --- | --- | --- | --- | --- | --- |"]
        for o in t["organic"]:
            reg = o["registered"].isoformat() if o["registered"] else ""
            title = o["title"].replace("|", "/")
            kind = f"{o['kind']} ({o['why']})" if o["why"] else o["kind"]
            out.append(f"| {o['rank']} | {o['site']} | {kind} | {reg} | "
                       f"{'yes' if o['town_in_name'] else ''} | {title} | {o['shown'].replace('|', '/')} |")
        if t["results"]["check_url"]:
            out += ["", f"See the page Google showed: {t['results']['check_url']}"]
        out.append("")

    tc = t.get("town_counts")
    if tc:
        out += ["## Searches from inside the town", "",
                f"Google Ads monthly searches by people in {t['location'] or 'the town'}, averaged over "
                f"the last 12 months (via DataForSEO). Unlike the niche checker's count, this includes "
                f"searches without the town's name, like \"{row['search_phrase']} near me\". Google lumps "
                f"similar phrases together and gives each the group's number; those are counted once.", "",
                f"Estimate: {tc['total']:,} searches x {settings['call_rate']:.0%} call rate x "
                f"${t['value_per_call']:,.2f} per call (today's payout) = **${tc['est']:,.0f}/mo**.", "",
                "| Phrase | Searches/mo | Cost per click | Counted |", "| --- | ---: | ---: | --- |"]
        for e in tc["rows"]:
            searches = f"{e['searches']:,}" if e["searches"] is not None else ""
            cpc = f"${e['cpc']:,.2f}" if e["cpc"] else ""
            out.append(f"| {e['phrase']} | {searches} | {cpc} | {'yes' if e['counted'] else e['note']} |")
        out.append("")

    out += ["## Domain names", "", "| Domain | Status |", "| --- | --- |"]
    out += [f"| {d} | {'not registered' if s == 'free' else s} |" for d, s in t["domains"]]
    out += ["", "_\"Not registered\" comes from the registry. A registrar may still price some names "
            "as premium._", ""]
    path = OUT_DIR / f"{t['slug']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out))
    return path


def update_summary(checked: list[dict], settings: dict, today: date) -> None:
    rows = {}
    if SUMMARY_FILE.exists():
        with SUMMARY_FILE.open(newline="") as fh:
            rows = {r["key"]: r for r in csv.DictReader(fh)}
    for t in checked:
        row, c, ls = t["row"], t.get("counts", {}), t["leadsmart"]
        weakest_now = min((b["reviews"] for b in t["pack"]), default="") if t["pack"] else ""
        key = opp.item_key(row["city"], row["state"], row["offer"])
        tc, before = t.get("town_counts"), rows.get(key, {})
        rows[key] = {
            # searches from the town: keep an earlier lookup's numbers when not looked up this run
            "searches_from_town_mo": tc["total"] if tc else before.get("searches_from_town_mo", ""),
            "est_earnings_from_town_mo": (round(tc["est"]) if tc
                                          else before.get("est_earnings_from_town_mo", "")),
            "verdict": t["verdict"], "city": row["city"], "state": row["state"], "offer": row["offer"],
            "est_earnings_mo": round(t["est_now"]), "ease": row["ease"],
            "map_pack_weakest_now": weakest_now,
            "map_pack_weakest_before": row["map_pack_weakest_reviews"],
            "map_pack_changes": "; ".join(t["pack_changes"]),
            "soft_spots": t["soft"] if t["results"] else "",
            "directories": c.get("directory", "") if t["results"] else "",
            "young_sites": c.get("young", "") if t["results"] else "",
            "strong_sites": c.get("strong", "") if t["results"] else "",
            "middle_sites": c.get("middle", "") if t["results"] else "",
            "unknown_age_sites": c.get("age unknown", "") if t["results"] else "",
            "ads_on_page": t["results"]["ads"] if t["results"] else "",
            "local_services_ads": ("yes" if t["results"]["local_services"] else "no") if t["results"] else "",
            "leadsmart_payout_now": ls["payout_now"] if ls["payout_now"] is not None else "",
            "leadsmart_zips_now": ls["zips_now"],
            "free_domains": " ".join(d for d, s in t["domains"] if s == "free"),
            "search": t["keyword"], "checked_at": today.isoformat(),
            "report": f"verify/{t['slug']}.md", "key": key,
        }
    ordered = sorted(rows.values(), key=lambda r: (VERDICT_ORDER.get(r["verdict"], 9),
                                                   -float(r["est_earnings_mo"] or 0)))
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY_FILE.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SUMMARY_FIELDS)
        w.writeheader()
        w.writerows(ordered)


# ------------------------------------------------------------------ main
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check the best towns in opportunities.csv and say how each looks.")
    p.add_argument("--town", action="append", default=[], metavar='"CITY, ST"',
                   help="check this town (repeat for more); default: the top towns by settings.ini [verify]")
    p.add_argument("--job", help='only this job, by its search phrase (e.g. "water damage"); '
                                 "without it, --town checks every job found for the town")
    p.add_argument("--top", type=int, help="check this many top towns instead of max_towns")
    p.add_argument("--fresh", action="store_true",
                   help="look up again even if already done (Google results today, search counts this month)")
    p.add_argument("--search-counts", action="store_true",
                   help="also look up Google Ads searches from inside each town (about 9 cents each)")
    args = p.parse_args(argv)

    settings = load_settings()
    picked = pick_towns(settings, args.town, args.top, args.job)
    if not picked:
        print("No towns to check. Loosen [verify] in settings.ini or name one with --town.")
        return 1
    for row in picked:
        item = queue_item(row)
        row["zips"] = item.get("zips", "").split()
        row["checked_payout"] = float(item.get("checked_payout") or row["payout_typical"] or 0)
        row["checked_zips"] = int(item.get("checked_zips") or 0)

    login = load_login()
    serp = Serp(*login) if login else None
    google_off = "" if serp else "no DataForSEO login"
    if not serp:
        print("No DataForSEO login in .env, so Google results are skipped (see the top of this script).")
    rdap = Rdap()
    offers = opp.load_offers()
    export_date, payouts = leadsmart_now(picked)
    today = date.today()

    checked = []
    print(f"Checking {len(picked)} town(s).\n")
    for row in picked:
        try:
            t = check_town(row, serp, rdap, settings, offers, export_date, payouts, args.fresh, today,
                           args.search_counts)
        except SerpError as e:
            print(f"Google results stopped: {e}. The rest are checked without them.")
            serp, google_off = None, "Google results stopped, see above"
            t = check_town(row, None, rdap, settings, offers, export_date, payouts, args.fresh, today,
                           args.search_counts)
        if t["results"] is None and not t["error"]:
            t["error"] = google_off
        checked.append(t)
        lines = summary_lines(t, settings)
        print(f"{row['city']}, {row['state']} | {row['search_phrase']} | "
              f"${t['est_now']:,.0f}/mo, ease {row['ease']} | {t['verdict'].upper()}")
        print(f"  Map pack:   {lines['map']}")
        print(f"  Top 10:     {lines['top10']}")
        if t["results"]:
            print(f"  Ads:        {lines['ads']}")
        if lines.get("town_counts"):
            print(f"  Searches:   {lines['town_counts']}")
        print(f"  LeadSmart:  {lines['leadsmart']}")
        print(f"  Domains:    {lines['domains']}")
        print(f"  Report:     {_show(write_report(t, settings, today))}\n")

    rdap.save()
    update_summary(checked, settings, today)
    terms_missing = sorted({t["row"]["offer"] for t in checked if not t["leadsmart"]["terms"]})
    if terms_missing:
        print("Offer terms not noted yet (ask LeadSmart once per offer: minimum call length, hours, "
              "repair vs replacement; then fill the terms column in offers.csv): " + "; ".join(terms_missing))
    if serp:
        lost = (f" Plus {serp.lost} cut off on the way, likely charged too (about ${serp.lost_cost:.3f})."
                if serp.lost else "")
        print(f"DataForSEO: {_n(serp.searches, 'Google search', 'Google searches')}, "
              f"{_n(serp.count_lookups, 'search-count lookup')}, charged ${serp.spent:.3f}.{lost}")
    print(f"Summary: {_show(SUMMARY_FILE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
