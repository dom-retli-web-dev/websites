#!/usr/bin/env python3
"""Builds public/ from content/. Python 3 standard library only.

    python3 cypressroofingtx.com/build.py

Edit the settings below or a file in content/, run this, then commit the result.
PHONE is the call tracking number. To change it (or set TRACKING_SCRIPT), edit it below,
run this script, commit.
"""
import datetime
import hashlib
import html
import json
import re
import subprocess
from pathlib import Path

# ---------------------------------------------------------------- settings
PHONE = "346-567-0106"  # call tracking number
FORM_ENDPOINT = "https://formspree.io/f/moewjdvk"  # this site's own Formspree form
TRACKING_SCRIPT = "" # WhatConverts script src, e.g. "//s.example.com/000000.js"

# ---------------------------------------------------------------- fixed facts
DOMAIN = "cypressroofingtx.com"
SITE = f"https://{DOMAIN}"
BRAND = "Cypress Roofing TX"
EMAIL = f"contact@{DOMAIN}"

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
PUBLIC = ROOT / "public"
ASSETS = PUBLIC / "assets"

LIVE = bool(FORM_ENDPOINT)
PHONE_SHOWN = PHONE
TEL = "+1" + re.sub(r"\D", "", PHONE)[-10:]

SERVICES = [
    ("roof-repair", "Roof Repair"),
    ("roof-replacement", "Roof Replacement"),
    ("roof-leak-repair", "Roof Leak Repair"),
    ("storm-damage-roof-repair", "Storm & Hail Damage"),
    ("roof-inspection", "Roof Inspection"),
    ("impact-resistant-shingles", "Impact-Resistant Shingles"),
    ("metal-roofing", "Metal Roofing"),
]
SERVICE_AREAS = ["Cypress", "Katy", "Spring", "Tomball", "Jersey Village", "Hockley", "Waller"]
AREA_PAGES = [("roofing-katy-tx", "Katy"), ("roofing-spring-tx", "Spring"), ("roofing-tomball-tx", "Tomball"),
              ("roofing-jersey-village-tx", "Jersey Village"), ("roofing-hockley-tx", "Hockley"), ("roofing-waller-tx", "Waller")]


def asset(path):
    """Asset URL with a content hash, so long caching never serves a stale file."""
    digest = hashlib.sha1((PUBLIC / path).read_bytes()).hexdigest()[:8]
    return f"/{path}?v={digest}"


def city(name):
    return {"@type": "City", "name": name, "containedInPlace": {"@type": "State", "name": "Texas"}}


def esc(text):
    return html.escape(text, quote=True)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def last_changed(file):
    """When this content file last changed: today if it has uncommitted edits, else its last commit date.
    Only used to start page-dates.json on the first build that keeps dates (see dated())."""
    today = datetime.date.today().isoformat()
    try:
        if git("status", "--porcelain", "--", str(file)):
            return today
        return git("log", "-1", "--format=%cs", "--", str(file)) or today
    except (OSError, subprocess.CalledProcessError):
        return today


def load_pages():
    pages = {}
    for file in sorted(CONTENT.glob("*.html")):
        head, body = file.read_text(encoding="utf-8").split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
        meta["slug"] = file.stem
        meta["body"] = body.strip()
        if "updated" in meta:
            meta["pinned"] = meta["updated"]  # an "updated:" line overrides the automatic date
        meta["updated"] = PLACEHOLDER  # the real date is set after rendering, see dated()
        pages[file.stem] = meta
    return pages


def human_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def url_path(slug):
    return "/" if slug == "index" else f"/{slug}"


def call_link(cls, label=None):
    return f'<a class="{cls} wc-phone" href="tel:{TEL}">{label or PHONE_SHOWN}</a>'


def tokens(text):
    """Placeholders usable inside content files."""
    out = text.replace("{{phone}}", call_link("tel"))
    out = out.replace("{{email}}", f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    out = out.replace("{{form}}", estimate_form())
    out = re.sub(r"\{\{img:([\w./-]+)\}\}", lambda m: asset(f"assets/images/{m[1]}"), out)
    return out


def estimate_form():
    options = "".join(f"<option>{esc(name)}</option>" for _, name in SERVICES)
    return f"""<form class="form" action="{FORM_ENDPOINT or '#'}" method="POST">
<input type="hidden" name="_subject" value="New roofing request from {DOMAIN}">
<input type="hidden" name="_next" value="{SITE}/thank-you">
<input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="form-row">
<div class="field"><label for="f-name">Name</label><input id="f-name" type="text" name="name" autocomplete="name" required></div>
<div class="field"><label for="f-phone">Phone</label><input id="f-phone" type="tel" name="phone" autocomplete="tel" required></div>
</div>
<div class="form-row">
<div class="field"><label for="f-email">Email <span class="opt">(optional)</span></label><input id="f-email" type="email" name="email" autocomplete="email"></div>
<div class="field"><label for="f-zip">ZIP code</label><input id="f-zip" type="text" name="zip" inputmode="numeric" autocomplete="postal-code" required></div>
</div>
<div class="field"><label for="f-service">What do you need?</label><select id="f-service" name="service">{options}<option>Not sure</option></select></div>
<div class="field"><label for="f-msg">What is going on with the roof?</label><textarea id="f-msg" name="message" rows="4"></textarea></div>
<button class="btn btn--lg btn--block" type="submit">Request My Free Estimate</button>
<p class="fine">By sending this you agree that an independent local roofing contractor may call, text or email you about your request. Consent is not a condition of buying anything. See our <a href="/privacy-policy">Privacy Policy</a>.</p>
</form>"""


def header(slug):
    def link(href, label):
        current = ' aria-current="page"' if href == url_path(slug) else ""
        return f'<a href="{href}"{current}>{label}</a>'

    drop = "".join(f"<li>{link('/' + s, esc(n))}</li>" for s, n in SERVICES)
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><nav class="nav" aria-label="Main">
<a class="brand" href="/"><img src="{asset('assets/images/logo-mark.svg')}" width="42" height="42" alt=""><span><strong>Cypress Roofing</strong><small>Cypress, Texas</small></span></a>
<button class="nav__toggle" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
<ul class="nav__links" id="menu">
<li class="has-drop">{link('/services', 'Roofing Services')}<ul class="drop">{drop}</ul></li>
<li>{link('/service-areas', 'Service Areas')}</li>
<li>{link('/guides', 'Homeowner Guides')}</li>
<li>{link('/about', 'About')}</li>
<li>{link('/estimate', 'Free Estimate')}</li>
</ul>
{call_link('btn nav__call')}
</nav></header>"""


def footer():
    services = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in SERVICES)
    areas = "".join(f'<li><a href="/{s}">Roofing in {n}</a></li>' for s, n in AREA_PAGES)
    return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div><p class="footer-brand">{BRAND}</p>
<p>Help with roof repair, replacement and storm damage for homes in Cypress and nearby towns. One request, a free estimate, no obligation.</p>
<p>This is a service-area business. We do not operate a staffed office in Cypress, TX.</p>
<p>{call_link('footer-phone')}<br><a href="mailto:{EMAIL}">{EMAIL}</a></p></div>
<div><h2>Services</h2><ul>{services}</ul></div>
<div><h2>Areas</h2><ul><li><a href="/">Roofing in Cypress</a></li>{areas}<li><a href="/service-areas">All service areas</a></li></ul></div>
<div><h2>Company</h2><ul><li><a href="/about">About</a></li><li><a href="/contact">Contact</a></li><li><a href="/how-your-request-works">How your request works</a></li><li><a href="/faq">Roofing FAQ</a></li><li><a href="/privacy-policy">Privacy Policy</a></li><li><a href="/terms">Terms of Use</a></li><li><a href="/accessibility">Accessibility</a></li></ul></div>
</div>
<p class="footer-note">{BRAND} is a referral service. Your request goes to an independent local contractor, who inspects the roof, gives you the estimate and does the work.</p>
<p class="footer-note">&copy; {datetime.date.today().year} {BRAND}. All rights reserved.</p>
</div></footer>
<div class="callbar">{call_link('btn', 'Call ' + PHONE_SHOWN)}<a class="btn btn--light" href="/estimate">Free Estimate</a></div>"""


def breadcrumb_trail(page, pages):
    trail = []
    node = page
    while node["slug"] != "index":
        trail.insert(0, node)
        node = pages[node.get("parent", "index")]
    return [pages["index"]] + trail


def crumbs_html(trail):
    items = []
    for node in trail[:-1]:
        items.append(f'<li><a href="{url_path(node["slug"])}">{esc(node["crumb"])}</a></li>')
    items.append(f'<li aria-current="page">{esc(trail[-1]["crumb"])}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def schema(page, trail):
    slug, kind = page["slug"], page.get("kind", "page")
    url = SITE + url_path(slug)
    org = {
        "@type": "RoofingContractor",
        "@id": f"{SITE}/#organization",
        "name": BRAND,
        "url": f"{SITE}/",
        "logo": f"{SITE}/assets/images/logo.png",
        "email": EMAIL,
        "description": "Referral service that connects homeowners in Cypress, Texas with independent local roofing contractors.",
        "areaServed": [city(town) for town in SERVICE_AREAS],
    }
    org["telephone"] = TEL
    website = {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": BRAND,
               "publisher": {"@id": org["@id"]}}
    webpage = {"@type": {"about": "AboutPage", "contact": "ContactPage"}.get(slug, "WebPage"),
               "@id": f"{url}#webpage", "url": url, "name": page["title"],
               "description": page["desc"], "isPartOf": {"@id": website["@id"]},
               "dateModified": page["updated"], "inLanguage": "en-US"}
    graph = [org, website, webpage]
    if len(trail) > 1:
        webpage["breadcrumb"] = {"@id": f"{url}#breadcrumb"}
        graph.append({"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n["crumb"], "item": SITE + url_path(n["slug"])}
            for i, n in enumerate(trail, 1)]})
    if kind in ("service", "area", "home"):
        town = page.get("town", "Cypress")
        graph.append({"@type": "Service", "@id": f"{url}#service", "name": page["h1"],
                      "serviceType": page.get("service_type", "Roofing"), "url": url,
                      "provider": {"@id": org["@id"]},
                      "areaServed": city(town)})
        webpage["about"] = {"@id": f"{url}#service"}
    if kind == "guide":
        graph.append({"@type": "Article", "@id": f"{url}#article", "headline": page["h1"],
                      "description": page["desc"], "datePublished": page.get("published", page["updated"]),
                      "dateModified": page["updated"], "mainEntityOfPage": {"@id": webpage["@id"]},
                      "author": {"@id": org["@id"]}, "publisher": {"@id": org["@id"]},
                      "image": f"{SITE}/assets/images/og.png"})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, separators=(",", ":"))
    return f'<script type="application/ld+json">{data}</script>'


def hero(page, trail):
    kind = page.get("kind", "page")
    buttons = (f'<div class="hero__cta">{call_link("btn btn--lg", "Call " + PHONE_SHOWN)}'
               '<a class="btn btn--lg btn--outline" href="/estimate">Get a Free Estimate</a></div>')
    lead = f'<p class="hero__lead">{page["lead"]}</p>' if "lead" in page else ""
    if kind == "home":
        return f"""<section class="hero hero--home">
<img class="hero__art" src="{asset('assets/images/hero-shingle-roof-closeup.jpg')}" width="1600" height="900" alt="" fetchpriority="high">
<div class="wrap"><div class="hero__copy"><p class="hero__eyebrow">Roofing help for Cypress homes</p><h1>{esc(page['h1'])}</h1>{lead}{buttons}
<ul class="hero__points"><li>Free estimates</li><li>No obligation</li><li>Serving Cypress and nearby towns</li></ul></div></div></section>"""
    cta = buttons if kind in ("service", "area", "guide") else ""
    return f"""<section class="hero hero--page"><div class="wrap">{crumbs_html(trail)}
<h1>{esc(page['h1'])}</h1>{lead}{cta}</div></section>"""


def aside(page, pages):
    related = ""
    if "related" in page:
        links = "".join(f'<li><a href="/{s}">{esc(pages[s]["crumb"])}</a></li>'
                        for s in page["related"].split(", "))
        related = f'<div class="card"><h2>Related</h2><ul class="related">{links}</ul></div>'
    return f"""<aside class="aside"><div class="card card--cta"><h2>Talk to a local roofer</h2>
<p>Describe the problem once. A contractor who covers your ZIP follows up.</p>
{call_link('btn btn--block')}<a class="btn btn--outline btn--block" href="/estimate">Send a request</a></div>{related}</aside>"""


def cta_band(page):
    town = page.get("town", "Cypress")
    return f"""<section class="cta-band"><div class="wrap"><h2>Need a roofer in {esc(town)}?</h2>
<p>Tell us what you are seeing, and a local roofing contractor will follow up. Free estimate, no obligation.</p>
<div class="hero__cta">{call_link('btn btn--lg', 'Call ' + PHONE_SHOWN)}<a class="btn btn--lg btn--outline" href="/estimate">Get a Free Estimate</a></div></div></section>"""


def render(page, pages):
    slug, kind = page["slug"], page.get("kind", "page")
    url = SITE + url_path(slug)
    trail = breadcrumb_trail(page, pages)
    body = tokens(page["body"])
    if kind in ("service", "guide", "area"):
        stamp = ""
        if kind == "guide":
            when = datetime.date.fromisoformat(page["updated"])
            stamp = f'<p class="stamp">Updated {when:%B} {when.day}, {when.year}</p>'
        if kind == "area":
            nearby = "".join(f'<li><a href="/{s}">{n}, TX</a></li>' for s, n in AREA_PAGES if s != slug)
            body += f'<h2>Nearby areas we take requests from</h2><ul class="checks">{nearby}<li><a href="/">Cypress, TX</a></li></ul>'
        body = f'<div class="wrap layout"><article class="prose">{stamp}{body}</article>{aside(page, pages)}</div>'
    elif kind == "page":
        body = f'<div class="wrap"><article class="prose prose--narrow">{body}</article></div>'
    band = "" if slug in ("estimate", "thank-you", "404", "privacy-policy", "terms") else cta_band(page)
    robots = "noindex, follow" if "noindex" in page else "index, follow, max-image-preview:large"
    canonical = "" if slug == "404" else f'<link rel="canonical" href="{url}">\n'
    tracking = f'<script src="{TRACKING_SCRIPT}"></script>\n' if TRACKING_SCRIPT else ""
    title, desc = esc(page["title"]), esc(page["desc"])
    og_type = "article" if kind == "guide" else "website"
    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{canonical}<meta name="robots" content="{robots}">
<meta name="theme-color" content="#12352c">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/images/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="{asset('assets/images/logo-mark.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="{asset('assets/style.css')}">
{schema(page, trail)}
</head>
<body>
{header(slug)}
<main id="main">
{hero(page, trail)}
{body}
{band}
</main>
{footer()}
<script src="{asset('assets/main.js')}" defer></script>
{tracking}</body>
</html>
"""


def write_support_files(pages):
    urls = "".join(
        f"  <url><loc>{SITE}{url_path(s)}</loc><lastmod>{p['updated']}</lastmod></url>\n"
        for s, p in pages.items() if "noindex" not in p)
    (PUBLIC / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    (PUBLIC / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    (PUBLIC / "_headers").write_text(
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  X-Frame-Options: SAMEORIGIN\n\n"
        "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n")

    wrangler = ROOT / "wrangler.jsonc"
    if not LIVE:
        wrangler.unlink(missing_ok=True)
        return
    wrangler.write_text(f"""// Written by build.py. Static-only Worker: just the files in ./public.
{{
  "name": "cypress-roofing-tx",
  "compatibility_date": "2026-12-08",
  "routes": [{{ "pattern": "{DOMAIN}", "custom_domain": true }}],
  "workers_dev": false,
  "preview_urls": false,
  "assets": {{
    "directory": "./public",
    "html_handling": "auto-trailing-slash",
    "not_found_handling": "404-page"
  }}
}}
""")


# ---------------------------------------------------------------- page dates
DATES_FILE = ROOT / "page-dates.json"
PLACEHOLDER = "1901-01-01"  # pages are rendered with this date, then given their real one
NOT_CONTENT = [
    re.compile(r"\?v=[0-9a-f]+"),                          # asset cache-busting hashes
    re.compile(r"<!-- HEAD_SCRIPTS -->.*?</head>", re.S),  # tracking scripts
    re.compile(r"&copy; \d{4}"),                           # the copyright year
]


def dated(pages, rendered):
    """Sets each page's date (sitemap lastmod, schema dateModified, "Updated" lines) to the day what the
    built page says last changed: its words, links, schema, phone number, menus. Asset hashes, tracking
    scripts and the copyright year don't count. Each page's fingerprint and date are kept in
    page-dates.json, which is committed with the site. An "updated: YYYY-MM-DD" front matter line wins."""
    try:
        known = json.loads(DATES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}
    today = datetime.date.today().isoformat()
    record, out = {}, {}
    for slug, text in rendered.items():
        page = pages[slug]
        plain = text
        for pattern in NOT_CONTENT:
            plain = pattern.sub("", plain)
        mark = hashlib.sha256(plain.encode("utf-8")).hexdigest()[:16]
        old = known.get(slug)
        if page.get("pinned"):
            date = page["pinned"]
        elif old and old["fingerprint"] == mark:
            date = old["date"]
        elif not known:
            date = last_changed(CONTENT / f"{slug}.html")  # first build that keeps dates: start from git
        else:
            date = today
        date = max(date, page.get("published", date))
        page["updated"] = date
        record[slug] = {"date": date, "fingerprint": mark}
        out[slug] = text.replace(PLACEHOLDER, date).replace(human_date(PLACEHOLDER), human_date(date))
    DATES_FILE.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out


def main():
    pages = load_pages()
    # Home first in the sitemap, then services, areas, guides, the rest.
    order = {"home": 0, "service": 1, "area": 2, "guide": 3, "page": 4}
    pages = dict(sorted(pages.items(), key=lambda kv: (order[kv[1].get("kind", "page")], kv[0])))
    out = dated(pages, {slug: render(page, pages) for slug, page in pages.items()})
    for slug, text in out.items():
        (PUBLIC / f"{slug}.html").write_text(text, encoding="utf-8")
    write_support_files(pages)
    print(f"Built {len(pages)} pages into {PUBLIC}")
    if not LIVE:
        print("PREVIEW ONLY: set FORM_ENDPOINT in build.py. No wrangler.jsonc, so nothing deploys.")
    if PHONE.startswith("281-555-01"):
        print("Note: PHONE is still the fictional placeholder.")


if __name__ == "__main__":
    main()
