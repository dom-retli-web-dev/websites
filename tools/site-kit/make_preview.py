#!/usr/bin/env python3
"""Copies a built site to <domain>/dist/<name> so it can go on a temporary link before the domain is bought.

    python3 tools/site-kit/make_preview.py joethermheatingandcooling.com joe-preview

Every page in the copy is noindex, so Google doesn't list it. dist/ is gitignored. To put it online, the user runs
`PATH="/opt/homebrew/opt/node@24/bin:$PATH" npx wrangler deploy` in <domain>/dist, which updates the Worker called
<name>. Run build.py first.
"""
import json
import re
import shutil
import sys
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit(__doc__)
domain, name = sys.argv[1:]
if not re.fullmatch(r"[a-z0-9-]+", name):
    sys.exit("The name may only use a-z, 0-9 and dashes.")
site = Path(__file__).resolve().parent.parent.parent / domain
if not (site / "public/index.html").exists():
    sys.exit(f"{site}/public has no index.html. Build the site first.")
out = site / "dist" / name
if out.exists():
    shutil.rmtree(out)
shutil.copytree(site / "public", out, ignore=shutil.ignore_patterns(".DS_Store"))

pages = list(out.rglob("*.html"))
for page in pages:
    text, found = re.subn(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, nofollow">',
                          page.read_text(encoding="utf-8"))
    if found != 1:
        sys.exit(f"{page.name} has {found} robots tags, expected 1")
    page.write_text(text, encoding="utf-8")
(out / "sitemap.xml").unlink(missing_ok=True)
(out / "robots.txt").write_text("User-agent: *\nAllow: /\n")   # open, so search engines can read the noindex
headers = out / "_headers"
rules = headers.read_text() if headers.exists() else "/*\n"
headers.write_text(rules.replace("/*\n", "/*\n  X-Robots-Tag: noindex, nofollow\n", 1))
(site / "dist/wrangler.jsonc").write_text(json.dumps({
    "name": name, "compatibility_date": "2026-12-19", "workers_dev": True,
    "assets": {"directory": f"./{name}", "html_handling": "auto-trailing-slash", "not_found_handling": "404-page"},
}, indent=2) + "\n")
print(f"{len(pages)} pages copied to {out}")
