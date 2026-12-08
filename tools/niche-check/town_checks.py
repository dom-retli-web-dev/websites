"""Two checks on a niche checker result, used by `opportunities.py rank`.

Name share
    The niche checker's search counts are for the phrase typed anywhere in the US, so a town
    that shares its name with a bigger place is credited with that place's searches: Huntsville,
    Texas gets the same 1,300 searches for "huntsville roofing" as Huntsville, Alabama.
    NameShares.share() gives this town's part of everyone living in a place with that name: by
    population once zipcodes/population.csv is there (`leadsmart.py --get-population`),
    otherwise by number of zip codes, which is rougher.

Company name
    "magnolia roofing" turns out to be mostly people looking for companies called Magnolia
    Roofing. company_name_check() asks Google autocomplete what people type after the
    town-first phrase and returns a note when the suggestions read like company names
    ("... llc", "... reviews", "... and construction"). It is a prompt to look at Google's
    results by hand, not proof, so it changes no numbers.
"""
from __future__ import annotations

import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

import leadsmart

HERE = Path(__file__).resolve().parent
AUTOCOMPLETE_CACHE = HERE / ".cache" / "autocomplete.json"
COMPANY_CHECK_MIN_SEARCHES = 50  # smaller town-first phrases can't move the estimate much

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


def norm_name(name: str) -> str:
    """Compare place names whatever the spelling: 'St. Louis' = 'Saint Louis', 'Ft' = 'Fort'."""
    n = name.lower().replace(".", " ").replace("'", "")
    n = re.sub(r"\bsaint\b", "st", n)
    n = re.sub(r"\bmount\b", "mt", n)
    n = re.sub(r"\bfort\b", "ft", n)
    return re.sub(r"[^a-z0-9]", "", n)


# -------------------------------------------------------------- name share
class NameShares:
    def __init__(self, zip_db: dict | None = None, population: dict | None = None) -> None:
        zip_db = leadsmart.load_zip_database() if zip_db is None else zip_db
        population = leadsmart.load_population() if population is None else population
        self.basis = "population" if population else "zip codes"
        weights: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        for z, (place, state) in zip_db.items():
            weights[norm_name(place)][state] += population.get(z, 0) if population else 1
        self.weights = {name: dict(by_state) for name, by_state in weights.items()}
        self.available = bool(zip_db)

    def share(self, city: str, state: str) -> tuple[float | None, list[tuple[str, float]]]:
        """(this town's share of its name, [(other state, its share), ...] biggest first).
        (None, []) when the town isn't in the zip list under that name."""
        by_state = self.weights.get(norm_name(city)) if city else None
        if not by_state or not by_state.get(state):
            return None, []
        total = sum(by_state.values())
        others = sorted(((s, v / total) for s, v in by_state.items() if s != state and v > 0),
                        key=lambda kv: -kv[1])
        return by_state[state] / total, others


def describe_others(others: list[tuple[str, float]], limit: int = 3) -> str:
    def pct(v: float) -> str:
        return "<1%" if v < 0.005 else f"{v:.0%}"
    text = ", ".join(f"{s} {pct(v)}" for s, v in others[:limit])
    if len(others) > limit:
        text += f", +{len(others) - limit} more"
    return text


# ------------------------------------------------------------ company name
def suggest(query: str) -> list[str]:
    """What Google autocomplete suggests after `query` (US, English)."""
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": query})
    req = urllib.request.Request(url, headers={"User-Agent": leadsmart.USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8", "replace"))[1]


class Autocomplete:
    """Autocomplete answers, saved for 30 days so each phrase is asked about once a month.
    If Google refuses a request, no more are made this run."""

    def __init__(self, path: Path = AUTOCOMPLETE_CACHE, max_age_days: int = 30) -> None:
        self.path, self.max_age = path, max_age_days
        self.cache = json.loads(path.read_text()) if path.exists() else {}
        self.refused: str | None = None
        self.asked = 0

    def get(self, query: str) -> list[str] | None:
        hit = self.cache.get(query)
        if hit and (date.today() - date.fromisoformat(hit["date"])).days <= self.max_age:
            return hit["suggestions"]
        if self.refused:
            return None
        if self.asked:
            time.sleep(1.0)
        try:
            suggestions = suggest(query)
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            self.refused = str(e)
            return None
        self.asked += 1
        self.cache[query] = {"date": date.today().isoformat(), "suggestions": suggestions}
        return suggestions

    def save(self) -> None:
        if not self.asked:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cache, indent=1))
        tmp.replace(self.path)


COMPANY_HINT = re.compile(r"\b(llc|inc|ltd|corp|reviews?|group)\b|\b(and|&) (construction|restoration|remodeling)\b")
SERVICE_HINT = re.compile(r"\b(companies|contractors?|near me|services?|cost|prices?|estimates?)\b")


LOPSIDED = 3  # town-first phrasing has at least this many times the searches of job-first


def company_name_check(keywords: list[dict], phrase: str, state: str,
                       autocomplete: Autocomplete) -> str:
    """A note when the town-first phrase ("magnolia roofing") looks like a company name, else ''.

    Needs both signs:
    1. The searches are lopsided: the town-first phrasing has at least 3 times the searches of
       the job-first ones ("magnolia roofing" 390, "roofing magnolia" 10). Plenty of towns have
       a "<Town> Roofing" company, but when people mostly want a roofer, both orders get typed.
    2. Google autocomplete reads like company names. Only the words a suggestion adds to the
       phrase are looked at: llc, inc, reviews, group, "and construction" and the like count as
       'company'; companies, contractors, near me, cost, or the town's own state count as
       'service'. At least 2 must read like a company and outnumber the service ones."""
    phrase = phrase.lower().strip()

    def vol(k: dict) -> int:
        return k.get("volume") or 0

    town_first = [k for k in keywords if (k.get("keyword") or "").lower().endswith(" " + phrase)]
    job_first = [k for k in keywords if (k.get("keyword") or "").lower().startswith(phrase + " ")]
    if not town_first:
        return ""
    top = max(town_first, key=vol)
    other = max((vol(k) for k in job_first), default=0)
    if vol(top) < COMPANY_CHECK_MIN_SEARCHES or vol(top) < LOPSIDED * max(other, 1):
        return ""
    query = top["keyword"].lower()
    suggestions = autocomplete.get(query)
    if not suggestions:
        return ""
    own_state = {state.lower(), STATE_NAMES.get(state, "").lower()}
    query_words = set(query.split())
    company, service = [], 0
    for s in suggestions:
        extra = " ".join(w for w in s.lower().split() if w not in query_words)
        if not extra:
            continue
        if SERVICE_HINT.search(extra) or own_state & set(extra.split()) or STATE_NAMES.get(state, "?").lower() in extra:
            service += 1
        elif COMPANY_HINT.search(extra):
            company.append(s)
    if len(company) < 2 or len(company) <= service:
        return ""
    job_first_text = (f'"{max(job_first, key=vol)["keyword"]}" only {other:,}' if job_first
                      else "the other order none")
    return (f'maybe a company name: "{query}" has {vol(top):,} searches/mo but {job_first_text}, '
            f'and Google suggests {"; ".join(company[:3])}')
