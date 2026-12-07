#!/usr/bin/env python3
"""Write wrangler.generated.json for the www-redirect Worker.

Every custom domain in a site's wrangler config ("routes" entries with
"custom_domain": true) gets a www. twin. The Worker answers the www. name and
301-redirects it to the bare domain, and `wrangler deploy` creates the www DNS
records. A www. name a site already serves itself is left out.

A site whose domain was attached in the dashboard has no routes to read, so its
domain is listed in DASHBOARD_DOMAINS below instead.

The deploy workflow runs this; run it by hand to see which names it would add.
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "wrangler.generated.json"

STRING = r'"(?:\\.|[^"\\])*"'

# Domains attached to a site's Worker in the Cloudflare dashboard, not in its
# wrangler config. Each one gets a www. redirect like the others.
DASHBOARD_DOMAINS = [
    "thedelightedbaker.com",
]


def parse_jsonc(text):
    """JSON with // and /* */ comments and trailing commas, as wrangler.jsonc allows."""
    text = re.sub(STRING + r"|//[^\n]*|/\*.*?\*/",
                  lambda m: m.group(0) if m.group(0).startswith('"') else "",
                  text, flags=re.S)
    text = re.sub(STRING + r"|,(\s*[}\]])",
                  lambda m: m.group(0) if m.group(1) is None else m.group(1),
                  text)
    return json.loads(text)


def site_domains():
    """Every custom domain the sites serve: their wrangler configs' routes, plus DASHBOARD_DOMAINS."""
    served = {d.strip().lower() for d in DASHBOARD_DOMAINS}
    for path in sorted(ROOT.glob("*/wrangler.json*")):
        try:
            config = parse_jsonc(path.read_text())
        except ValueError as err:
            sys.exit(f"Could not read {path.relative_to(ROOT)}: {err}")
        for route in config.get("routes") or []:
            if isinstance(route, dict) and route.get("custom_domain") and route.get("pattern"):
                served.add(route["pattern"].strip().lower())
    for path in ROOT.glob("*/wrangler.toml"):
        print(f"Skipping {path.relative_to(ROOT)}: only wrangler.json/.jsonc are read.")
    return served


def main():
    served = site_domains()
    www = sorted("www." + d for d in served if not d.startswith("www.") and "www." + d not in served)

    OUT.write_text(json.dumps({
        "name": "www-redirects",
        "main": "worker.js",
        "compatibility_date": "2026-12-07",
        "workers_dev": False,
        "preview_urls": False,
        "routes": [{"pattern": d, "custom_domain": True} for d in www],
    }, indent=2) + "\n")

    print(f"{len(www)} www name(s) to redirect:" + "".join(f"\n  {d}" for d in www))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"count={len(www)}\n")


if __name__ == "__main__":
    main()
