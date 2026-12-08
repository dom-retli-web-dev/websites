#!/usr/bin/env python3
"""Evidence for picking each offer's search phrase in offers.csv.

    python3 keyword_research.py autocomplete   # Google autocomplete next to city names (free, no login)
    python3 keyword_research.py ads            # Google Ads volumes via the niche checker's sub-niche lookup

Both resume where they stopped and save raw results next to this file
(keyword-autocomplete.json, keyword-research.json). The niche checker allows only about 11
sub-niche lookups a day, so `ads` stops cleanly when it hits that and finishes on a later day.
Conclusions are written up in keyword-research.md.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import niche_check as nc
import town_checks

HERE = Path(__file__).resolve().parent
AUTOCOMPLETE_FILE = HERE / "keyword-autocomplete.json"
ADS_FILE = HERE / "keyword-research.json"

# A big city, a mid city and a small one in each region we sampled.
CITIES = [("houston", "tx"), ("charlotte", "nc"), ("conroe", "tx"), ("fort collins", "co")]

# offer -> (words typed before/after the city, candidate phrases to score)
OFFERS = {
    "Main Roofing - Nationwide - Variable Rate": (["roofing", "roofer"], ["roofing", "roofer", "roofing company", "roofing contractor", "roof repair", "roof replacement"]),
    "Main Plumbing - Nationwide - Variable Rate": (["plumber", "plumbing"], ["plumber", "plumbing", "emergency plumber", "plumbing company", "plumbing services"]),
    "Main HVAC - Nationwide - Variable Rate": (["hvac", "ac repair"], ["hvac", "hvac repair", "ac repair", "air conditioning repair", "hvac company", "heating and cooling"]),
    "Main Electrician - Nationwide - Variable Rate": (["electrician", "electrical"], ["electrician", "electrical contractor", "electrical company", "electrical services", "emergency electrician"]),
    "Main Appliance Repair - Nationwide - Variable Rate": (["appliance repair", "appliance"], ["appliance repair", "appliance repair service", "washer repair", "refrigerator repair"]),
    "Main Pest Control - Nationwide - Variable Rate": (["pest control", "exterminator"], ["pest control", "exterminator", "pest control company", "termite control", "bed bug exterminator"]),
    "Main Gutters - Nationwide - Variable Rate - Install only": (["gutter", "gutters"], ["gutter installation", "gutters", "gutter company", "seamless gutters", "gutter replacement", "gutter installers"]),
    "Bath Remodeling": (["bathroom remodel", "bath remodel"], ["bathroom remodel", "bathroom remodeling", "bathroom renovation", "bath remodel", "bathroom remodel contractor"]),
    "Kitchen Remodeling": (["kitchen remodel", "kitchen"], ["kitchen remodel", "kitchen remodeling", "kitchen renovation", "kitchen remodel contractor"]),
    "Pool Services": (["pool service", "pool"], ["pool service", "pool cleaning", "pool company", "pool repair", "pool cleaning service"]),
    "Water Damage Removal": (["water damage", "water removal"], ["water damage restoration", "water damage repair", "water damage", "water removal", "flood cleanup", "water damage cleanup"]),
    "Fire Damage": (["fire damage", "fire restoration"], ["fire damage restoration", "fire damage repair", "fire restoration", "smoke damage cleanup", "fire damage cleanup"]),
    "Biohazard": (["biohazard", "crime scene cleanup"], ["biohazard cleanup", "crime scene cleanup", "biohazard cleaning", "hoarder cleanup", "trauma cleanup"]),
    "Mold Removal": (["mold removal", "mold"], ["mold removal", "mold remediation", "mold inspection", "black mold removal"]),
    "Waterproofing": (["basement waterproofing", "waterproofing"], ["basement waterproofing", "waterproofing", "foundation waterproofing", "waterproofing company"]),
    "Foundation Repair": (["foundation repair", "foundation"], ["foundation repair", "foundation repair company", "foundation contractor", "slab repair", "foundation company"]),
    "Siding Services - Up to $120": (["siding", "siding contractor"], ["siding contractor", "siding installation", "siding company", "siding repair", "vinyl siding", "siding"]),
    "Windows": (["window replacement", "windows"], ["window replacement", "replacement windows", "window installation", "window company", "windows"]),
    "Garage Door - Nationwide up to $80": (["garage door", "garage door repair"], ["garage door repair", "garage door company", "garage door installation", "garage door opener repair", "garage door service"]),
    "Decking Variable Rate": (["deck builder", "deck"], ["deck builder", "deck contractor", "deck repair", "deck company", "deck builders"]),
    "Painting": (["painters", "house painters"], ["house painters", "painters", "painting contractor", "painting company", "house painting", "exterior painting"]),
    "Solar Inbound - Variable Rate": (["solar", "solar panels"], ["solar panel installation", "solar panels", "solar company", "solar installer", "solar companies"]),
}

# offer -> seed for the Ads lookup (one lookup each)
ADS_SEEDS = {
    "Main Roofing - Nationwide - Variable Rate": "roofing",
    "Main Plumbing - Nationwide - Variable Rate": "plumber",
    "Main HVAC - Nationwide - Variable Rate": "hvac",
    "Main Electrician - Nationwide - Variable Rate": "electrician",
    "Main Appliance Repair - Nationwide - Variable Rate": "appliance repair",
    "Main Pest Control - Nationwide - Variable Rate": "pest control",
    "Main Gutters - Nationwide - Variable Rate - Install only": "gutters",
    "Bath Remodeling": "bathroom remodel",
    "Kitchen Remodeling": "kitchen remodel",
    "Pool Services": "pool service",
    "Water Damage Removal": "water damage",
    "Fire Damage": "fire damage",
    "Biohazard": "biohazard cleanup",
    "Mold Removal": "mold removal",
    "Waterproofing": "basement waterproofing",
    "Foundation Repair": "foundation repair",
    "Siding Services - Up to $120": "siding",
    "Windows": "window replacement",
    "Garage Door - Nationwide up to $80": "garage door repair",
    "Decking Variable Rate": "deck builder",
    "Painting": "house painting",
    "Solar Inbound - Variable Rate": "solar panels",
}


# ------------------------------------------------------------- autocomplete
_suggest = town_checks.suggest


def _strip_place(text: str, city: str, st: str) -> str:
    t = " " + text.lower() + " "
    for w in (city, st, "near me", "texas", "north carolina", "colorado"):
        t = t.replace(f" {w} ", " ")
    t = re.sub(r"\b(\w+?)(es|s)\b", r"\1", t)  # fold plurals: roofers -> roofer
    return " ".join(t.split())


def autocomplete() -> None:
    """Score each candidate: a suggestion that equals it (city removed) earns 10 minus its
    position in the list. Higher = what people more often type next to a city name."""
    raw = json.loads(AUTOCOMPLETE_FILE.read_text()) if AUTOCOMPLETE_FILE.exists() else {}
    for offer, (seeds, candidates) in OFFERS.items():
        queries = [q for city, _ in CITIES for seed in seeds for q in (f"{seed} {city}", f"{city} {seed}")]
        for q in queries:
            if q in raw:
                continue
            try:
                raw[q] = _suggest(q)
            except urllib.error.HTTPError as e:
                AUTOCOMPLETE_FILE.write_text(json.dumps(raw, indent=1))
                sys.exit(f"Google answered HTTP {e.code} on '{q}'; stopped. Run again later to finish.")
            time.sleep(1.0)
        AUTOCOMPLETE_FILE.write_text(json.dumps(raw, indent=1))

        scores = dict.fromkeys(candidates, 0)
        for city, st in CITIES:
            for seed in seeds:
                for q in (f"{seed} {city}", f"{city} {seed}"):
                    for pos, s in enumerate(raw.get(q, [])):
                        n = _strip_place(s, city, st)
                        for c in candidates:
                            if n == _strip_place(c, city, st):
                                scores[c] += 10 - pos
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        print(f"{offer[:40]:40} " + " | ".join(f"{c} {s}" for c, s in ranked), flush=True)
    print("Saved", AUTOCOMPLETE_FILE.name)


# --------------------------------------------------------------------- ads
def ads() -> None:
    results = json.loads(ADS_FILE.read_text()) if ADS_FILE.exists() else {}
    client = nc.Client()
    nc.ensure_member(client)
    for offer, seed in ADS_SEEDS.items():
        if seed in results.get(offer, {}):
            continue
        try:
            subs = client.subniches(seed, "Houston,Texas,United States")
        except (nc.RateLimited, nc.ToolError) as e:
            ADS_FILE.write_text(json.dumps(results, indent=1))
            left = sum(1 for o, s in ADS_SEEDS.items() if s not in results.get(o, {}))
            sys.exit(f"Stopped: {e}\n{left} offers left; run again tomorrow to finish.")
        results.setdefault(offer, {})[seed] = subs
        ADS_FILE.write_text(json.dumps(results, indent=1))
        top = sorted(subs, key=lambda s: -s["volume"])[:4]
        print(f"{seed:24} " + " | ".join(f"{s['keyword']} {s['volume']:,}" for s in top), flush=True)
        time.sleep(3)
    print("All offers done. Saved", ADS_FILE.name)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "autocomplete":
        autocomplete()
    elif step == "ads":
        ads()
    else:
        sys.exit(__doc__)
