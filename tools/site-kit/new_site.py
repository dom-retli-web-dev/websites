#!/usr/bin/env python3
"""Starts a new local service site from tools/site-kit/template. Python 3 standard library only.

    python3 tools/site-kit/new_site.py example.com            # copy the template to ./example.com/
    python3 tools/site-kit/new_site.py example.com --stubs    # after filling site.json: one stub per
                                                               # service, town and guide it lists

--dest DIR puts the new folder somewhere other than the repo root (handy for a dry run).
Never overwrites a file that already exists.
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
REPO = KIT.parent.parent
TEMPLATE = KIT / "template"
SKELETONS = KIT / "skeletons"

EDIT_WITH_AI = """# Editing this site

`public/` is generated. Edit `content/` or `site.json`, then run:

```bash
python3 {domain}/build.py && python3 tools/site-kit/audit.py {domain}
```

The CSS, script and images in `public/assets/` are edited directly (then rebuild, which refreshes their
cache-busting hashes). Colors live in `site.json` under `colors`; the build writes them into `style.css`.
Each page's date (sitemap `lastmod`, schema `dateModified`, guide "Updated" lines) is the day what the
built page says last changed: its words, links, schema, phone number or menus, whatever file the change
came from. Stylesheet versions, tracking scripts and the copyright year don't count. The build keeps each
page's fingerprint and date in `page-dates.json`: commit it with the site, and never edit `sitemap.xml` or
`page-dates.json` by hand. To force a date, add an `updated: YYYY-MM-DD` line to that file's front matter.

## Going live

1. Phone: `phone` in `site.json`. Keep the format the site already uses. A 555-01xx number is a placeholder.
2. Form: `form_endpoint` in `site.json` (this site's own Formspree form). Until it is set, the build writes no
   `wrangler.jsonc`, so nothing deploys.
3. Call tracking: `tracking_script` in `site.json` (WhatConverts script src).
4. Build, audit, commit on `main`, push. Then the once-per-domain checklist in the repo README.

## Photos

Files listed under `placeholder_photos` in `site.json` are free-license stand-ins (Unsplash or Pexels;
sources in `RESEARCH.md`) until the owner's own photos replace them. To swap them, give Claude the new
photos: each one is matched to a slot, resized to that slot (hero 1600 px wide, the others 1200 x 800),
renamed for what it shows, given new alt text and a caption, and the placeholder file is deleted and taken
off `placeholder_photos`. Captions say what is in the photo, never "our work". The audit lists the
placeholders still in use.

## Keyword map (one page per search intent; do not add pages that compete)

| Page | Owns |
| --- | --- |
| `/` | TODO trade / pro / company in {city_hint} |
| TODO | TODO |

No town page for the main city: the homepage is that page.

## Rules for any copy

- The site reads like a local business ("Call us", "Request your free estimate"). That independent local
  contractors give the estimates and do the work is said quietly, in three places only: the small print at
  the bottom of every page, one sentence at the end of About, and the How It Works page. Never write that
  it does the work ("our crew", "our technicians", "we repair"), and never lead with "we are a referral
  service" anywhere else.
- Never invent reviews, ratings, licenses, awards, years in business, job counts, prices, an address, a
  founder or team member, or a company history. No BBB, Google, Angi or HomeAdvisor badges.
- The homepage trust strip (`trust_badges` in site.json) holds four true claims. "Calls answered 24/7"
  (or "day or night") goes there or anywhere else only if the call network really answers 24/7; then set
  `"calls_24_7": true`, or the audit fails.
- Plain, short sentences. No em dashes, no exclamation marks, no filler adjectives.
- A town page needs true facts about that town. No find-and-replace pages.
- Every fact with a date, a law or a number is in RESEARCH.md with its source. Recheck them once a year.
"""

RESEARCH = """# Research notes for {domain}

Not published (it sits outside `public/`). Every local fact, law, statistic or date used on the site goes
here with its source, so it can be rechecked. Recheck everything once a year. Last full check: TODO.

## Keyword research

- Job + town scores: tools/niche-check/reports/ and tools/niche-check/verify/
- Services chosen (5 or 6) and why:
- Towns chosen (5 or 6) and why:

## Facts used on the site

| Fact | Where used | Source | Checked |
| --- | --- | --- | --- |
| TODO | TODO | TODO URL | TODO |

## Photos

| File | Page and slot | Source page | Photographer | License | Status |
| --- | --- | --- | --- | --- | --- |
| TODO | TODO | TODO URL | TODO | Unsplash / Pexels license | placeholder |
"""


def fill_json(path, domain):
    text = path.read_text(encoding="utf-8")
    cfg = json.loads(text)
    cfg["domain"] = domain
    cfg["worker_name"] = re.sub(r"[^a-z0-9]+", "-", domain.lower()).strip("-")
    cfg["compatibility_date"] = datetime.date.today().isoformat()
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def create(domain, dest):
    site = dest / domain
    if site.exists():
        sys.exit(f"{site} already exists. Nothing changed.")
    shutil.copytree(TEMPLATE, site)
    fill_json(site / "site.json", domain)
    (site / "EDIT_WITH_AI.md").write_text(EDIT_WITH_AI.format(domain=domain, city_hint="the main city"), encoding="utf-8")
    (site / "RESEARCH.md").write_text(RESEARCH.format(domain=domain), encoding="utf-8")
    print(f"Created {site}")
    print("Next:")
    print(f"  1. Fill in {domain}/site.json (services, areas, guides, words, colors).")
    print(f"  2. python3 tools/site-kit/new_site.py {domain} --stubs")
    print(f"  3. python3 tools/site-kit/make_brand_images.py {domain}")
    print("  4. Write the content, add placeholder photos, then build and audit.")
    print("  Preview: add this to .claude/launch.json configurations (pick a free port):")
    print(json.dumps({"name": domain.split(".")[0], "runtimeExecutable": "python3",
                      "runtimeArgs": [".claude/serve-static.py", f"{domain}/public", "8794"], "port": 8794}))


def stub(skeleton, target, values):
    if target.exists():
        print(f"  kept     content/{target.name} (already exists)")
        return
    text = (SKELETONS / skeleton).read_text(encoding="utf-8")
    for key, value in values.items():
        text = re.sub(rf"^{key}: .*$", f"{key}: {value}", text, count=1, flags=re.M)
    target.write_text(text, encoding="utf-8")
    print(f"  created  content/{target.name}")


def stubs(domain, dest):
    site = dest / domain
    cfg = json.loads((site / "site.json").read_text(encoding="utf-8"))
    content = site / "content"
    st = cfg["state_abbr"]
    for key in ("services", "areas", "guides"):
        if any(slug.startswith("todo") for slug, _ in cfg.get(key, [])):
            sys.exit(f"site.json still has a TODO row under {key}. Fill it in (or delete it) first.")
    services = [slug for slug, _ in cfg["services"]]
    # Starting "related" links so the first build works; adjust them to the real topic links later.
    for i, (slug, name) in enumerate(cfg["services"]):
        others = (services[i + 1:] + services[:i])[:3]
        stub("service.html", content / f"{slug}.html", {
            "title": f"{name} in {{{{city}}}}, {{{{st}}}} | TODO short angle (under 60 characters)",
            "h1": f"{name} in {{{{city}}}}, {{{{st}}}}", "crumb": name, "service_type": name,
            "related": ", ".join(others)})
    for slug, town in cfg["areas"]:
        stub("area.html", content / f"{slug}.html", {
            "title": f"{{{{trade_title}}}} in {town}, {st} | TODO short local angle (under 60 characters)",
            "h1": f"{{{{trade_title}}}} in {town}, {st}", "crumb": town, "town": town,
            "related": ", ".join(services[:3])})
    for slug, title in cfg.get("guides", []):
        stub("guide.html", content / f"{slug}.html", {
            "h1": title, "crumb": title, "published": datetime.date.today().isoformat(),
            "related": ", ".join(services[:2])})
    if not cfg.get("guides"):
        print("  site.json has no guides list, so no guide stubs. Add [slug, title] rows to make them.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain", help="bare domain, e.g. cypressroofingtx.com")
    ap.add_argument("--stubs", action="store_true", help="create stub pages for site.json's services, areas and guides")
    ap.add_argument("--dest", type=Path, default=REPO, help="parent folder (default: the repo root)")
    args = ap.parse_args()
    domain = args.domain.lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").strip("/")
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", domain):
        sys.exit(f"{args.domain!r} does not look like a domain")
    if args.stubs:
        stubs(domain, args.dest)
    else:
        create(domain, args.dest)


if __name__ == "__main__":
    main()
