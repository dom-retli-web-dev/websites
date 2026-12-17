#!/usr/bin/env python3
"""Builds public/ from content/ and site.json. Python 3 standard library only (works on 3.9).

    python3 <domain>/build.py

Edit site.json or a file in content/, run this, then commit the result, public/ included.
Made from tools/site-kit/template. EDIT_WITH_AI.md in this folder has the editing rules. The button, form,
sidebar and footer wording differs from the template on purpose: Washington bars unregistered firms from
advertising contracting work (RCW 18.27), so this site says everywhere that a contractor takes the job.

Content files are front matter, a line with ---, then HTML. Tokens usable in both:
  {{brand}} {{domain}} {{city}} {{state}} {{st}} {{region}} {{trade}} {{trade_title}} {{pro}} {{pros}} {{pro_short}}
  {{phone}} {{email}} {{form}} {{img:file.jpg}} {{updated}}
  {{service_list}} {{area_list}} {{guide_list}}
An unknown token stops the build, so a typo never reaches the live site.
"""
import datetime
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
PUBLIC = ROOT / "public"
CFG = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))

DOMAIN = CFG["domain"]
SITE = f"https://{DOMAIN}"
BRAND = CFG["brand"]
EMAIL = CFG.get("email") or f"contact@{DOMAIN}"
PHONE = CFG["phone"]
TEL = "+1" + re.sub(r"\D", "", PHONE)[-10:]
FORM_ENDPOINT = CFG.get("form_endpoint", "")
TRACKING_SCRIPT = CFG.get("tracking_script", "")
LIVE = bool(FORM_ENDPOINT)
CITY, STATE, ST = CFG["city"], CFG["state"], CFG["state_abbr"]
SERVICES = [tuple(s) for s in CFG["services"]]
AREAS = [tuple(a) for a in CFG["areas"]]
COLORS = CFG["colors"]

def plural(noun):
    """roofing contractor -> roofing contractors, water damage company -> water damage companies."""
    if re.search(r"[^aeiou]y$", noun):
        return noun[:-1] + "ies"
    return noun + ("es" if re.search(r"(s|x|z|ch|sh)$", noun) else "s")


WORDS = {
    "brand": BRAND, "domain": DOMAIN, "city": CITY, "state": STATE, "st": ST,
    "region": CFG["region"], "trade": CFG["trade"], "trade_title": CFG["trade_title"],
    "pro": CFG["pro"], "pros": CFG.get("pros") or plural(CFG["pro"]), "pro_short": CFG["pro_short"],
}
REQUIRED = ("title", "desc", "h1", "crumb")
ORDER = {"home": 0, "service": 1, "area": 2, "guide": 3, "page": 4}


class BuildError(Exception):
    pass


def esc(text):
    return html.escape(text, quote=True)


def asset(path):
    """Asset URL with a content hash, so a year of browser caching never serves a stale file."""
    file = PUBLIC / path
    if not file.exists():
        raise BuildError(f"missing file public/{path}")
    return f"/{path}?v={hashlib.sha1(file.read_bytes()).hexdigest()[:8]}"


def place(name):
    return {"@type": "City", "name": name, "containedInPlace": {"@type": "State", "name": STATE}}


def url_path(slug):
    return "/" if slug == "index" else f"/{slug}"


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


# ---------------------------------------------------------------- dates from git
def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def last_changed(file):
    """Today if the file has uncommitted edits, else the date of the last commit that changed it.
    Only used to start page-dates.json on the first build that keeps dates (see dated())."""
    today = datetime.date.today().isoformat()
    try:
        if git("status", "--porcelain", "--", str(file)):
            return today
        return git("log", "-1", "--format=%cs", "--", str(file)) or today
    except (OSError, subprocess.CalledProcessError):
        return today


# ---------------------------------------------------------------- loading
def words(text, where):
    """Fills the plain-word tokens ({{city}}, {{pro}} ...) from site.json."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: WORDS.get(m[1], m[0]), text)


def load_pages():
    pages = {}
    for file in sorted(CONTENT.glob("*.html")):
        raw = file.read_text(encoding="utf-8")
        if "\n---\n" not in raw:
            raise BuildError(f"content/{file.name}: no --- line after the front matter")
        head, body = raw.split("\n---\n", 1)
        meta = {}
        for line in head.strip().splitlines():
            if ": " not in line:
                raise BuildError(f"content/{file.name}: bad front matter line: {line!r}")
            key, value = line.split(": ", 1)
            meta[key.strip()] = words(value.strip(), f"content/{file.name}")
            if "{{" in meta[key.strip()]:
                raise BuildError(f"content/{file.name}: unknown token in {key}: {value}")
        for key in REQUIRED:
            if key not in meta:
                raise BuildError(f"content/{file.name}: front matter needs {key}:")
        kind = meta.setdefault("kind", "page")
        if kind not in ORDER:
            raise BuildError(f"content/{file.name}: kind must be one of {', '.join(ORDER)}")
        meta["slug"] = file.stem
        meta["body"] = body.strip()
        if "updated" in meta:
            meta["pinned"] = meta["updated"]  # an "updated:" line overrides the automatic date
        meta["updated"] = PLACEHOLDER  # the real date is set after rendering, see dated()
        pages[file.stem] = meta
    return pages


def check(pages):
    if "index" not in pages:
        raise BuildError("content/index.html is missing")
    for slug, _ in SERVICES:
        if pages.get(slug, {}).get("kind") != "service":
            raise BuildError(f"site.json lists service {slug}, but content/{slug}.html is missing or not kind: service")
    for slug, town in AREAS:
        page = pages.get(slug)
        if not page or page.get("kind") != "area" or page.get("town") != town:
            raise BuildError(f"site.json lists area {slug} ({town}), but content/{slug}.html is missing, "
                             f"not kind: area, or its town: is not {town}")
    for slug, page in pages.items():
        if page["kind"] in ("service", "area") and "summary" not in page:
            raise BuildError(f"content/{slug}.html: service and area pages need summary: (one sentence)")
        for rel in filter(None, page.get("related", "").split(", ")):
            if rel not in pages:
                raise BuildError(f"content/{slug}.html: related page {rel} does not exist")
        parent = page.get("parent", "index")
        if slug != "index" and parent not in pages:
            raise BuildError(f"content/{slug}.html: parent {parent} does not exist")


# ---------------------------------------------------------------- pieces
def call_link(cls, label=None):
    return f'<a class="{cls} wc-phone" href="tel:{TEL}">{label or PHONE}</a>'


def link_list(pages, kind):
    rows = [p for p in pages.values() if p["kind"] == kind]
    if kind == "service":
        rows = [pages[s] for s, _ in SERVICES]
    elif kind == "area":
        rows = [pages[s] for s, _ in AREAS]
    return "".join(f'<h2><a href="{url_path(p["slug"])}">{esc(p["crumb"])}</a></h2>\n'
                   f'<p>{p.get("summary", p["desc"])}</p>\n' for p in rows)


def estimate_form():
    options = "".join(f"<option>{esc(name)}</option>" for _, name in SERVICES)
    return f"""<form class="form" action="{FORM_ENDPOINT or '#'}" method="POST">
<input type="hidden" name="_subject" value="New {esc(CFG['trade'])} request from {DOMAIN}">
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
<div class="field"><label for="f-service">What happened?</label><select id="f-service" name="service">{options}<option>Not sure</option></select></div>
<div class="field"><label for="f-msg">{esc(CFG['form_message_label'])}</label><textarea id="f-msg" name="message" rows="4"></textarea></div>
<button class="btn btn--lg btn--block" type="submit">Send My Estimate Request</button>
<p class="fine">By sending this you agree that {esc(BRAND)} may pass it to an independent local {esc(CFG['pro'])}, who may call, text or email you about your request. Consent is not a condition of buying anything. See our <a href="/privacy-policy">Privacy Policy</a>.</p>
</form>"""


def image(name, where):
    """A photo or diagram in public/assets/images. Missing ones only warn, so drafts still build;
    the audit fails until every image exists."""
    if not (PUBLIC / "assets" / "images" / name).exists():
        print(f"  warning: {where} uses assets/images/{name}, which does not exist yet")
        return f"/assets/images/{name}"
    return asset(f"assets/images/{name}")


def tokens(text, page, pages):
    where = f"content/{page['slug']}.html"
    out = words(text, where)
    out = out.replace("{{phone}}", call_link("tel"))
    out = out.replace("{{email}}", f'<a href="mailto:{EMAIL}">{EMAIL.replace("@", "@<wbr>")}</a>')
    out = out.replace("{{form}}", estimate_form())
    out = out.replace("{{updated}}", nice_date(page["updated"]))
    out = out.replace("{{service_list}}", link_list(pages, "service"))
    out = out.replace("{{area_list}}", link_list(pages, "area"))
    out = out.replace("{{guide_list}}", link_list(pages, "guide"))
    out = re.sub(r"\{\{img:([\w./-]+)\}\}", lambda m: image(m[1], where), out)
    left = re.search(r"\{\{[^}]*\}\}", out)
    if left:
        raise BuildError(f"{where}: unknown token {left[0]}")
    return out


def header(slug, pages):
    def link(href, label):
        current = ' aria-current="page"' if href == url_path(slug) else ""
        return f'<a href="{href}"{current}>{label}</a>'

    drop = "".join(f"<li>{link('/' + s, esc(n))}</li>" for s, n in SERVICES)
    guides = f"<li>{link('/guides', 'Guides')}</li>" if "guides" in pages else ""
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><nav class="nav" aria-label="Main">
<a class="brand" href="/"><img src="{asset('assets/images/logo-mark.svg')}" width="42" height="42" alt=""><span><strong>{esc(BRAND)}</strong><small>{esc(CFG['brand_tagline'])}</small></span></a>
<button class="nav__toggle" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
<ul class="nav__links" id="menu">
<li class="has-drop">{link('/services', 'Services')}<ul class="drop">{drop}</ul></li>
<li>{link('/service-areas', 'Service Areas')}</li>
{guides}<li>{link('/about', 'About')}</li>
<li>{link('/estimate', 'Free Estimate')}</li>
</ul>
{call_link('btn nav__call')}
</nav></header>"""


def footer(pages):
    services = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in SERVICES)
    areas = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in AREAS)
    faq = f'<li><a href="/faq">Water damage FAQ</a></li>' if "faq" in pages else ""
    return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div><p class="footer-brand">{esc(BRAND)}</p>
<p>{words(CFG['footer_blurb'], 'site.json footer_blurb')}</p>
<p>{call_link('footer-phone')}<br><a href="mailto:{EMAIL}">{EMAIL.replace("@", "@<wbr>")}</a></p></div>
<div><h2>Services</h2><ul>{services}</ul></div>
<div><h2>Areas</h2><ul><li><a href="/">{esc(CITY)}</a></li>{areas}<li><a href="/service-areas">All service areas</a></li></ul></div>
<div><h2>Company</h2><ul><li><a href="/about">About</a></li><li><a href="/contact">Contact</a></li><li><a href="/how-your-request-works">How it works</a></li>{faq}<li><a href="/privacy-policy">Privacy Policy</a></li><li><a href="/terms">Terms of Use</a></li><li><a href="/accessibility">Accessibility</a></li></ul></div>
</div>
<p class="footer-note">&copy; {datetime.date.today().year} {esc(BRAND)}. All rights reserved. {esc(BRAND)} is a referral service, not a contractor. Your request goes to an independent local contractor, who gives you the estimate and does the work.</p>
</div></footer>
<div class="callbar">{call_link('btn', 'Call ' + PHONE)}<a class="btn btn--light" href="/estimate">Free Estimate</a></div>"""


def breadcrumb_trail(page, pages):
    trail, node = [], page
    while node["slug"] != "index":
        trail.insert(0, node)
        node = pages[node.get("parent", "index")]
    return [pages["index"]] + trail


def crumbs_html(trail):
    items = [f'<li><a href="{url_path(n["slug"])}">{esc(n["crumb"])}</a></li>' for n in trail[:-1]]
    items.append(f'<li aria-current="page">{esc(trail[-1]["crumb"])}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def schema(page, trail):
    slug, kind = page["slug"], page["kind"]
    url = SITE + url_path(slug)
    org = {
        "@type": "Organization",  # not a contractor type: the site arranges the work, see SKILL.md
        "@id": f"{SITE}/#organization",
        "name": BRAND,
        "url": f"{SITE}/",
        "logo": f"{SITE}/assets/images/logo.png",
        "image": f"{SITE}/assets/images/og.png",
        "telephone": TEL,
        "email": EMAIL,
        "description": words(CFG["org_description"], "site.json org_description"),
        "areaServed": [place(CITY)] + [place(town) for _, town in AREAS],
    }
    if CFG.get("same_as"):
        org["sameAs"] = CFG["same_as"]
    website = {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": BRAND,
               "alternateName": [DOMAIN], "publisher": {"@id": org["@id"]}, "inLanguage": "en-US"}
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
        graph.append({"@type": "Service", "@id": f"{url}#service", "name": page["h1"],
                      "serviceType": page.get("service_type", CFG["trade_title"]), "url": url,
                      "broker": {"@id": org["@id"]}, "areaServed": place(page.get("town", CITY))})
        webpage["about"] = {"@id": f"{url}#service"}
    if kind == "guide":
        published = page.get("published", page["updated"])
        graph.append({"@type": "Article", "@id": f"{url}#article", "headline": page["h1"],
                      "description": page["desc"], "datePublished": published,
                      "dateModified": page["updated"],
                      "mainEntityOfPage": {"@id": webpage["@id"]},
                      "author": {"@id": org["@id"]}, "publisher": {"@id": org["@id"]},
                      "image": f"{SITE}/assets/images/og.png"})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, separators=(",", ":"))
    return f'<script type="application/ld+json">{data}</script>'


def hero(page, trail):
    kind = page["kind"]
    buttons = (f'<div class="hero__cta">{call_link("btn btn--lg", "Call " + PHONE)}'
               '<a class="btn btn--lg btn--outline" href="/estimate">Request a Free Estimate</a></div>')
    lead = f'<p class="hero__lead">{page["lead"]}</p>' if "lead" in page else ""
    if kind == "home":
        img = CFG.get("hero_image")
        art = (f'<img class="hero__art" src="{asset("assets/images/" + img["file"])}" width="{img["width"]}" '
               f'height="{img["height"]}" alt="" fetchpriority="high">\n') if img else ""
        return f"""<section class="hero hero--home{'' if img else ' hero--plain'}">
{art}<div class="wrap"><div class="hero__copy"><p class="hero__eyebrow">{esc(words(CFG['hero_eyebrow'], 'site.json hero_eyebrow'))}</p><h1>{esc(page['h1'])}</h1>{lead}{buttons}
</div></div></section>
{trust_strip()}"""
    cta = buttons if kind in ("service", "area", "guide") else ""
    return f"""<section class="hero hero--page"><div class="wrap">{crumbs_html(trail)}
<h1>{esc(page['h1'])}</h1>{lead}{cta}</div></section>"""


# Line icons for the trust strip, drawn on a 24 grid (stroke only, so they take the accent color).
TRUST_ICONS = {
    "estimate": '<path d="M9 4h6v3H9z"/><path d="M15 5h2a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7'
                'a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "phone": '<path d="M6 3h3l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v3a3 3 0 0 1-3 3A15 15 0 0 1 3 6a3 3 0 0 1 3-3z"/>',
    "home": '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5h4v5"/>',
    "drop": '<path d="M12 3s-6 6.6-6 11a6 6 0 0 0 12 0c0-4.4-6-11-6-11z"/>',
}


def trust_strip():
    """The homepage badge row under the hero: four true claims, from site.json trust_badges."""
    badges = CFG.get("trust_badges") or []
    if len(badges) != 4 or any(len(b) != 3 for b in badges):
        raise BuildError("site.json trust_badges: give exactly four [icon, title, detail] badges")
    items = []
    for icon, title, detail in badges:
        if icon not in TRUST_ICONS:
            raise BuildError(f"site.json trust_badges: unknown icon {icon!r} (use one of {', '.join(TRUST_ICONS)})")
        items.append(f'<li><span class="trust__icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                     f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                     f'{TRUST_ICONS[icon]}</svg></span><span><strong>{esc(words(title, "site.json trust_badges"))}'
                     f'</strong><small>{esc(words(detail, "site.json trust_badges"))}</small></span></li>')
    return f'<div class="trust"><div class="wrap"><ul class="trust__list">{"".join(items)}</ul></div></div>'


def aside(page, pages):
    related = ""
    if page.get("related"):
        links = "".join(f'<li><a href="{url_path(s)}">{esc(pages[s]["crumb"])}</a></li>'
                        for s in page["related"].split(", "))
        related = f'<div class="card"><h2>Related</h2><ul class="related">{links}</ul></div>'
    town = page.get("town", CITY)
    return f"""<aside class="aside"><div class="card card--cta"><h2>Reach a local {esc(CFG['pro_short'])}</h2>
<p>Your call or request goes to an independent contractor who covers {esc(town)}. They look at the damage and give you a free estimate.</p>
{call_link('btn btn--block')}<a class="btn btn--outline btn--block" href="/estimate">Send the details</a></div>{related}</aside>"""


def cta_band(page):
    town = page.get("town", CITY)
    return f"""<section class="cta-band"><div class="wrap"><h2>Water damage in {esc(town)}?</h2>
<p>Call to reach an independent local contractor, or send the details and one will follow up. Free estimate, no obligation.</p>
<div class="hero__cta">{call_link('btn btn--lg', 'Call ' + PHONE)}<a class="btn btn--lg btn--outline" href="/estimate">Request a Free Estimate</a></div></div></section>"""


NO_BAND = ("estimate", "thank-you", "404", "privacy-policy", "terms")


def render(page, pages):
    slug, kind = page["slug"], page["kind"]
    url = SITE + url_path(slug)
    trail = breadcrumb_trail(page, pages)
    body = tokens(page["body"], page, pages)
    if kind in ("service", "guide", "area"):
        stamp = f'<p class="stamp">Updated {nice_date(page["updated"])}</p>' if kind == "guide" else ""
        if kind == "area":
            nearby = "".join(f'<li><a href="/{s}">{esc(n)}, {ST}</a></li>' for s, n in AREAS if s != slug)
            body += (f'<h2>Other towns on this site</h2><ul class="checks">{nearby}'
                     f'<li><a href="/">{esc(CITY)}, {ST}</a></li></ul>')
        body = f'<div class="wrap layout"><article class="prose">{stamp}{body}</article>{aside(page, pages)}</div>'
    elif kind == "page":
        body = f'<div class="wrap"><article class="prose prose--narrow">{body}</article></div>'
    band = "" if slug in NO_BAND else cta_band(page)
    robots = "noindex, follow" if "noindex" in page else "index, follow, max-image-preview:large"
    canonical = "" if slug == "404" else f'<link rel="canonical" href="{url}">\n'
    tracking = f'<script src="{TRACKING_SCRIPT}"></script>\n' if TRACKING_SCRIPT else ""
    title, desc = esc(page["title"]), esc(page["desc"])
    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{canonical}<meta name="robots" content="{robots}">
<meta name="theme-color" content="{COLORS['brand']}">
<meta property="og:type" content="{'article' if kind == 'guide' else 'website'}">
<meta property="og:site_name" content="{esc(BRAND)}">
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
<!-- HEAD_SCRIPTS -->
{tracking}</head>
<body>
{header(slug, pages)}
<main id="main">
{hero(page, trail)}
{body}
{band}
</main>
{footer(pages)}
<script src="{asset('assets/main.js')}" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- support files
def write_theme():
    """Writes site.json's colors into the :root block at the top of style.css."""
    css_file = PUBLIC / "assets" / "style.css"
    css = css_file.read_text(encoding="utf-8")
    names = ["brand", "brand_2", "brand_deep", "link", "accent", "accent_dark", "accent_ink",
             "on_accent", "ink", "ink_soft", "line", "cream"]
    block = "".join(f"  --{n.replace('_', '-')}: {COLORS[n]};\n" for n in names)
    new = re.sub(r"/\* theme:start \*/.*?/\* theme:end \*/",
                 lambda m: "/* theme:start */\n" + block + "  /* theme:end */", css, count=1, flags=re.S)
    if new != css:
        css_file.write_text(new, encoding="utf-8")


def write_support_files(pages):
    urls = "".join(f"  <url><loc>{SITE}{url_path(s)}</loc><lastmod>{p['updated']}</lastmod></url>\n"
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
  "name": "{CFG['worker_name']}",
  "compatibility_date": "{CFG['compatibility_date']}",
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
        out[slug] = text.replace(PLACEHOLDER, date).replace(nice_date(PLACEHOLDER), nice_date(date))
    DATES_FILE.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out


def main():
    try:
        pages = load_pages()
        check(pages)
        pages = dict(sorted(pages.items(), key=lambda kv: (ORDER[kv[1]["kind"]], kv[0])))
        write_theme()
        out = {slug: render(page, pages) for slug, page in pages.items()}
    except BuildError as err:
        sys.exit(f"Build stopped: {err}")
    out = dated(pages, out)
    for old in PUBLIC.glob("*.html"):
        if old.stem not in out:
            old.unlink()  # a page removed from content/ disappears from the site too
    for slug, text in out.items():
        (PUBLIC / f"{slug}.html").write_text(text, encoding="utf-8")
    write_support_files(pages)
    print(f"Built {len(pages)} pages into {PUBLIC}")
    if not LIVE:
        print("PREVIEW ONLY: set form_endpoint in site.json. No wrangler.jsonc, so nothing deploys.")
    if re.search(r"555-?01\d\d$", PHONE):
        print("Note: phone is still the fictional 555-01xx placeholder.")
    print(f"Next: python3 tools/site-kit/audit.py {DOMAIN}")


if __name__ == "__main__":
    main()
