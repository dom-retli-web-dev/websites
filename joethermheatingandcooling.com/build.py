#!/usr/bin/env python3
"""Builds public/ from content/ and site.json. Python 3 standard library only (works on 3.9).

    python3 <domain>/build.py

Edit site.json or a file in content/, run this, then commit the result, public/ included.
Made from tools/site-kit/template, then rewritten for a real one-man contractor: first person, his reviews, his
license, his schema. EDIT_WITH_AI.md in this folder has the editing rules.

Content files are front matter, a line with ---, then HTML. Tokens usable in both:
  {{brand}} {{domain}} {{city}} {{state}} {{st}} {{region}} {{trade}} {{trade_title}} {{pro}} {{pros}} {{pro_short}}
  {{phone}} {{email}} {{form}} {{img:file.jpg}} {{updated}}
  {{service_list}} {{area_list}} {{guide_list}}
  {{review:robert}}        a review from site.json, word for word
  {{review_count}}         how many reviews are on the site
  {{stars}} {{rating_count}} {{review_source}}   his rating and where it's from (site.json, "rating")
  {{rating}}               the rating as a line with a star; {{rating_date}} is the day it was checked
  {{rating_link}}          where it's from, linked to his profile once site.json has its url
  {{text:label}}           a link that opens a text to Joe; {{textbtn:label}} is the button version
  {{hand:SIZE:WORDS}}      hand lettering (hand.py), capitals SIZE px tall; | starts a new line
  {{signature}} {{call_button}} {{license_line}} (prints nothing until license_number is set)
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
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from hand import hand, signature  # noqa: E402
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
# Michigan bars anyone without a license from advertising licensed trade work (Admin. Code R 339.5102), so the
# site can't deploy until Joe's mechanical contractor license number is in site.json.
MISSING = [k for k in ("form_endpoint", "license_number") if not CFG.get(k, "").strip()]
LIVE = not MISSING
CITY, STATE, ST = CFG["city"], CFG["state"], CFG["state_abbr"]
SERVICES = [tuple(s) for s in CFG["services"]]
AREAS = [tuple(a) for a in CFG["areas"]]
GUIDES = [tuple(g) for g in CFG["guides"]]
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
    "stars": CFG["rating"]["stars"], "rating_count": str(CFG["rating"]["count"]), "review_source": CFG["rating"]["source"],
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
    kind = "Place" if name == "Downriver" else "City"   # Downriver is an area of many towns, not a city
    return {"@type": kind, "name": name, "containedInPlace": {"@type": "State", "name": STATE}}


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
    for slug, _ in GUIDES:
        if pages.get(slug, {}).get("kind") != "guide":
            raise BuildError(f"site.json lists guide {slug}, but content/{slug}.html is missing or not kind: guide")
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


SMS_HOUSE = ("Hi Joe. Photos of my current system are attached.\nHouse or mobile home: \nSquare footage: \nTown: "
             "\nWritten quote I want beat (if any): ")
SMS_MOBILE = ("Hi Joe. I have a mobile home. Photos of my current system are attached.\nSquare footage: \nTown: "
              "\nWritten quote I want beat (if any): ")


def text_link(cls, label, page=None):
    """Opens a text to Joe with the details he needs already started, so the customer only fills in blanks."""
    body = SMS_MOBILE if page and "mobile-home" in page["slug"] else SMS_HOUSE
    return f'<a class="{cls}" href="sms:{TEL}?&amp;body={quote(body)}">{label}</a>'


def what_to_text(page):
    home = "The square footage of the home" if "mobile-home" in page["slug"] else \
        "House or mobile home, and the square footage"
    items = ("A photo of the whole unit", "A photo of the label with the model number", home, "Your town",
             "Your written quote, if you have one")
    return f'<ol class="steps">{"".join(f"<li>{i}</li>" for i in items)}</ol>'


def text_card(page):
    """What the text buttons open on a computer, where a text link often does nothing (main.js). Phones never see it."""
    return f"""<dialog class="textcard" id="textcard" aria-labelledby="textcard-title">
<div class="textcard__head">
<h2 id="textcard-title">Text me from your phone</h2>
<form method="dialog"><button class="textcard__close">Close</button></form>
<p class="textcard__number wc-phone">{PHONE}</p>
</div>
<div class="textcard__body">
<p class="textcard__ask">What to send me:</p>
{what_to_text(page)}
<ul class="textcard__else"><li>No phone handy? <a href="/estimate">Use the form</a></li>
<li class="textcard__mac" hidden>On a Mac? <a href="sms:{TEL}">Open Messages</a></li></ul>
</div>
</dialog>"""


def license_line(before="", after=""):
    number = CFG.get("license_number", "").strip()
    return f"{before}Michigan mechanical contractor license {esc(number)}{after}" if number else ""


REVIEWS = {r["id"]: r for r in CFG["reviews"]}
RATING = CFG["rating"]


def rating_line(cls="rating"):
    """His rating, always with how many reviews and where it's from. Links to the reviews page."""
    return (f'<p class="{cls}"><span class="rating__star" aria-hidden="true">★</span> <a href="/reviews">'
            f'<strong>{esc(RATING["stars"])} stars</strong> from {RATING["count"]} reviews</a> on {esc(RATING["source"])}</p>')


def review(key):
    """A customer's own words, exactly as they wrote them. Never edit one, and never add one that isn't real."""
    r = REVIEWS.get(key)
    if not r:
        raise BuildError(f"no review {key!r} in site.json")
    initial = hand(r["name"][0], size=20, weight=15, label=False)
    notable = f'<p class="slip__notable">Stood out: {esc(", ".join(r["notable"]))}</p>' if r.get("notable") else ""
    return (f'<figure class="slip"><figcaption><span class="slip__initial">{initial}</span>'
            f'<span><strong>{esc(r["name"])}</strong><span class="slip__what">{esc(RATING["source"])} review, '
            f'<time datetime="{r["date"]}">{nice_date(r["date"])}</time></span></span></figcaption>'
            f'<blockquote class="review"><p>{esc(r["text"])}</p></blockquote>{notable}</figure>')


# The marked-up estimate in the homepage hero: what a big company's price has to cover, with a red line through
# everything that isn't the equipment or the person doing the work.
KEEP = ["The furnace or AC", "The guy who puts it in"]
CUT = ["The salesman’s commission", "The call center", "The office and the manager", "The manager’s manager", "The TV ads"]
STRIKE = ["M2 9C60 5 130 11 198 6", "M3 6C70 10 120 4 197 9", "M2 8C50 4 140 10 198 5", "M4 5C80 9 120 5 196 10",
          "M2 9C70 6 150 8 198 5"]


def quote_sheet():
    keep = "".join(f"<li>{esc(t)}</li>" for t in KEEP)
    cut = "".join(f'<li><s>{esc(t)}<svg class="strike" style="--i:{i}" viewBox="0 0 200 14" preserveAspectRatio="none" '
                  f'aria-hidden="true"><path d="{STRIKE[i]}"/></svg></s></li>' for i, t in enumerate(CUT))
    return f"""<div class="sheet"><p class="sheet__head"><strong>Estimate</strong><span>What you’re paying for</span></p>
<ul class="sheet__keep">{keep}</ul>
<ul class="sheet__cut">{cut}</ul>
<div class="sheet__sign">{hand("YOU PAY FOR THE|FIRST TWO. THAT'S IT.", 25, label="You pay for the first two. That's it.")}{signature(width=118)}</div></div>"""


def link_list(pages, kind):
    rows = [pages[s] for s, _ in {"service": SERVICES, "area": AREAS, "guide": GUIDES}[kind]]
    items = "".join(f'<li><a href="{url_path(p["slug"])}"><strong>{esc(p["crumb"])}</strong></a>'
                    f'<p>{p.get("summary", p["desc"])}</p></li>\n' for p in rows)
    return f'<ul class="board">\n{items}</ul>'


def estimate_form():
    options = "".join(f"<option>{esc(name)}</option>" for _, name in SERVICES)
    return f"""<form class="form" action="{FORM_ENDPOINT or '#'}" method="POST">
<input type="hidden" name="_subject" value="New job request from {DOMAIN}">
<input type="hidden" name="_next" value="{SITE}/thank-you">
<input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="form-row">
<div class="field"><label for="f-name">Your name</label><input id="f-name" type="text" name="name" autocomplete="name" required></div>
<div class="field"><label for="f-phone">Phone I can call or text</label><input id="f-phone" type="tel" name="phone" autocomplete="tel" required></div>
</div>
<div class="form-row">
<div class="field"><label for="f-town">Town or ZIP code</label><input id="f-town" type="text" name="town" autocomplete="postal-code" required></div>
<div class="field"><label for="f-service">What do you need?</label><select id="f-service" name="service">{options}<option>Not sure</option></select></div>
</div>
<fieldset class="field"><legend>Where is it going?</legend>
<label class="pick"><input type="radio" name="home_type" value="House" checked> House</label>
<label class="pick"><input type="radio" name="home_type" value="Mobile home"> Mobile home</label>
<label class="pick"><input type="radio" name="home_type" value="Something else"> Something else</label></fieldset>
<div class="form-row">
<div class="field"><label for="f-sqft">Square footage <span class="opt">(a guess is fine)</span></label><input id="f-sqft" type="text" name="square_footage" inputmode="numeric"></div>
<div class="field"><label for="f-quote">Written quote to beat <span class="opt">(optional)</span></label><input id="f-quote" type="text" name="quote_to_beat" placeholder="Company and price"></div>
</div>
<div class="field"><label for="f-msg">What’s going on?</label><textarea id="f-msg" name="message" rows="4"></textarea></div>
<button class="btn btn--lg btn--block" type="submit">Send it to Joe</button>
<p class="fine">By sending this you agree that Joe may call, text or email you about your request. Consent is not a condition of buying anything. See the <a href="/privacy-policy">Privacy Policy</a>.</p>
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
    out = out.replace("{{email}}", f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    out = out.replace("{{form}}", estimate_form())
    out = out.replace("{{updated}}", nice_date(page["updated"]))
    for kind in ("service", "area", "guide"):
        if "{{%s_list}}" % kind in out:
            out = out.replace("{{%s_list}}" % kind, link_list(pages, kind))
    out = out.replace("{{call_button}}", call_link("btn btn--lg", "Call " + PHONE))
    out = out.replace("{{license_line}}", license_line("My ", " is on every page of this site, so look it up."))
    out = out.replace("{{signature}}", signature())
    out = out.replace("{{review_count}}", str(len(REVIEWS)))
    out = out.replace("{{rating}}", rating_line())
    out = out.replace("{{rating_date}}", nice_date(RATING["as_of"]))
    source = f'<a href="{esc(RATING["url"])}">{esc(RATING["source"])}</a>' if RATING["url"] else esc(RATING["source"])
    out = out.replace("{{rating_link}}", source)   # links to his profile once site.json has the address
    out = re.sub(r"\{\{review:(\w+)\}\}", lambda m: review(m[1]), out)
    out = re.sub(r"\{\{text:([^}]+)\}\}", lambda m: text_link("tlink", m[1], page), out)
    out = re.sub(r"\{\{textbtn:([^}]+)\}\}", lambda m: text_link("btn btn--lg btn--text", m[1], page), out)
    out = re.sub(r"\{\{hand:(\d+):([^}]+)\}\}", lambda m: hand(m[2], int(m[1])), out)
    out = re.sub(r"\{\{img:([\w./-]+)\}\}", lambda m: image(m[1], where), out)
    left = re.search(r"\{\{[^}]*\}\}", out)
    if left:
        raise BuildError(f"{where}: unknown token {left[0]}")
    return out


NAV = [("/furnace-repair", "Furnace repair"), ("/furnace-replacement", "New furnace"), ("/ac-installation", "AC"),
       ("/mobile-home-furnace-replacement", "Mobile homes"),
       ("/beat-your-quote", "Beat your quote"), ("/service-areas", "Towns"), ("/reviews", "Reviews"),
       ("/about", "About")]


def header(slug, pages):
    links = "".join(f'<li><a href="{href}"{" aria-current=" + chr(34) + "page" + chr(34) if href == url_path(slug) else ""}>'
                    f"{label}</a></li>" for href, label in NAV)
    first, rest = BRAND[:len(CFG["owner"])], BRAND[len(CFG["owner"]):].strip()
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><nav class="nav" aria-label="Main">
<a class="brand" href="/"><strong>{esc(first)} <span>{esc(rest)}</span></strong></a>
<ul class="nav__links" id="menu">{links}</ul>
<p class="nav__call"><span>Call or text Joe</span>{call_link('nav__phone')}</p>
<button class="nav__toggle" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
</nav></header>"""


def footer(pages):
    services = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in SERVICES)
    areas = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in AREAS)
    guides = "".join(f'<li><a href="/{s}">{esc(n)}</a></li>' for s, n in GUIDES)
    return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div><p class="footer-brand">{esc(BRAND)}</p>
<p>One guy who installs and fixes furnaces and AC across {esc(CITY)}. Mobile homes too. Based in {esc(CFG["home_town"])}.</p>
<p>{call_link('footer-phone')}<br><a href="mailto:{EMAIL}">{EMAIL}</a></p></div>
<div><h2>What I do</h2><ul>{services}</ul></div>
<div><h2>Where I work</h2><ul class="two">{areas}<li><a href="/service-areas">All towns</a></li></ul></div>
<div><h2>Worth reading</h2><ul>{guides}<li><a href="/guides">All guides</a></li><li><a href="/faq">Questions people ask me</a></li><li><a href="/contact">Contact</a></li></ul></div>
</div>
<p class="footer-note">&copy; {datetime.date.today().year} {esc(BRAND)}. {license_line(after=". ")}<a href="/privacy-policy">Privacy</a> <a href="/terms">Terms</a> <a href="/accessibility">Accessibility</a></p>
</div></footer>
<div class="callbar">{call_link('btn', 'Call Joe')}{text_link('btn btn--text', 'Text photos')}</div>"""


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
    """Joe does the work himself, so the business is an HVACBusiness and the provider of each Service (the other
    sites in this repo are referral sites and must use Organization and broker). The address is only his town: he works at the
    customer's home. No review or rating markup: Google doesn't allow a business to mark up its own reviews."""
    slug, kind = page["slug"], page["kind"]
    url = SITE + url_path(slug)
    cities = [place(town) for _, town in AREAS]
    org = {
        "@type": "HVACBusiness",
        "@id": f"{SITE}/#organization",
        "name": BRAND,
        "url": f"{SITE}/",
        "logo": f"{SITE}/assets/images/logo.png",
        "image": f"{SITE}/assets/images/og.png",
        "telephone": TEL,
        "email": EMAIL,
        "description": words(CFG["org_description"], "site.json org_description"),
        "founder": {"@id": f"{SITE}/#joe"},
        "areaServed": cities,
    }
    if CFG.get("home_town"):   # the town only: he has no shop, and his home address stays private
        org["address"] = {"@type": "PostalAddress", "addressLocality": CFG["home_town"],
                          "addressRegion": CFG["state_abbr"], "addressCountry": "US"}
    if CFG.get("license_number", "").strip():
        org["hasCredential"] = {"@type": "EducationalOccupationalCredential", "credentialCategory": "license",
                                "name": "Michigan mechanical contractor license",
                                "identifier": CFG["license_number"].strip()}
    if CFG.get("same_as"):
        org["sameAs"] = CFG["same_as"]
    joe = {"@type": "Person", "@id": f"{SITE}/#joe", "name": CFG["owner"], "jobTitle": "HVAC contractor",
           "url": f"{SITE}/about", "worksFor": {"@id": org["@id"]}}
    website = {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": BRAND,
               "alternateName": [CFG["owner"], DOMAIN], "publisher": {"@id": org["@id"]}, "inLanguage": "en-US"}
    webpage = {"@type": {"about": "AboutPage", "contact": "ContactPage"}.get(slug, "WebPage"),
               "@id": f"{url}#webpage", "url": url, "name": page["title"],
               "description": page["desc"], "isPartOf": {"@id": website["@id"]},
               "dateModified": page["updated"], "inLanguage": "en-US"}
    graph = [org, joe, website, webpage]
    if len(trail) > 1:
        webpage["breadcrumb"] = {"@id": f"{url}#breadcrumb"}
        graph.append({"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n["crumb"], "item": SITE + url_path(n["slug"])}
            for i, n in enumerate(trail, 1)]})
    if kind in ("service", "area", "home"):
        graph.append({"@type": "Service", "@id": f"{url}#service", "name": page["h1"],
                      "serviceType": page.get("service_type", CFG["trade_title"]), "url": url,
                      "provider": {"@id": org["@id"]},
                      "areaServed": place(page["town"]) if "town" in page else cities})
        webpage["about"] = {"@id": f"{url}#service"}
    if kind == "guide":
        published = page.get("published", page["updated"])
        graph.append({"@type": "Article", "@id": f"{url}#article", "headline": page["h1"],
                      "description": page["desc"], "datePublished": published,
                      "dateModified": page["updated"],
                      "mainEntityOfPage": {"@id": webpage["@id"]},
                      "author": {"@id": joe["@id"]}, "publisher": {"@id": org["@id"]},
                      "image": f"{SITE}/assets/images/og.png"})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, separators=(",", ":"))
    return f'<script type="application/ld+json">{data}</script>'


MARKER = {"heating": ("hot", "M1 6 C 20 2, 46 3, 66 4 S 92 5, 99 2"),
          "cooling": ("cold", "M1 4 C 26 8, 50 3, 70 3 S 90 6, 99 4")}


def marked(text):
    """The homepage headline, with a red marker line under "heating" and a blue one under "cooling".
    "heating and cooling," gets a line of its own, so no browser splits it across two."""
    def line(m):
        cls, path = MARKER[m[1]]   # the outer span keeps a comma from wrapping to a line of its own
        return (f'<span class="keep"><span class="marker marker--{cls}">{m[1]}<svg viewBox="0 0 100 10" preserveAspectRatio="none" '
                f'aria-hidden="true"><path d="{path}"/></svg></span>{m[2]}</span>')
    text = re.sub(r"heating and cooling,?", r'<span class="together">\g<0></span>', esc(text))
    return re.sub(rf"({'|'.join(MARKER)})(,?)", line, text)


def hero(page, trail):
    kind = page["kind"]
    buttons = (f'<div class="hero__cta">{call_link("btn btn--lg", "Call " + PHONE)}'
               f'{text_link("btn btn--lg btn--text", "Text me photos", page)}</div>')
    lead = f'<p class="hero__lead">{page["lead"]}</p>' if "lead" in page else ""
    if kind == "home":
        return f"""<section class="hero hero--home"><div class="wrap"><div class="hero__copy"><h1>{marked(page['h1'])}</h1>{lead}{buttons}{rating_line("rating hero__rating")}
<p class="hero__or">Already have a written quote? <a href="/beat-your-quote">Send it to me and I’ll beat it.</a></p></div>
{quote_sheet()}</div></section>"""
    cta = buttons + rating_line("rating hero__rating") if kind in ("service", "area") or "cta" in page else ""
    return f"""<section class="hero hero--page"><div class="wrap">{crumbs_html(trail)}
<h1>{esc(page['h1'])}</h1>{lead}{cta}</div></section>"""


def aside(page, pages):
    related = ""
    if page.get("related"):
        links = "".join(f'<li><a href="{url_path(s)}">{esc(pages[s]["crumb"])}</a></li>'
                        for s in page["related"].split(", "))
        related = f'<div class="aside__more"><h2>Also worth a look</h2><ul class="related">{links}</ul></div>'
    return f"""<aside class="aside"><div class="note-card">{hand("TEXT ME THIS:", 22)}
{what_to_text(page)}
<p>It comes straight to me.</p>
{text_link('btn btn--block', 'Text ' + PHONE, page)}</div>{related}</aside>"""


def cta_band(page):
    place_name = " " + page.get("where", "in " + page["town"]) if "town" in page else ""   # nobody says "in Downriver"
    return f"""<section class="cta-band"><div class="wrap"><div><h2>Talk to the guy who does the work{esc(place_name)}.</h2>
<p>You’re the boss. Tell me what you need, get a straight price, and decide.</p>
<div class="hero__cta">{call_link('btn btn--lg btn--yellow', 'Call ' + PHONE)}{text_link('btn btn--lg btn--text', 'Text me photos', page)}</div></div>
{signature(width=230)}</div></section>"""


NO_BAND = ("estimate", "thank-you", "404", "privacy-policy", "terms", "accessibility")


def render(page, pages):
    slug, kind = page["slug"], page["kind"]
    url = SITE + url_path(slug)
    trail = breadcrumb_trail(page, pages)
    body = tokens(page["body"], page, pages)
    if kind in ("service", "guide", "area"):
        stamp = f'<p class="stamp">Updated {nice_date(page["updated"])}</p>' if kind == "guide" else ""
        body = f'<div class="wrap layout"><article class="prose">{stamp}{body}</article>{aside(page, pages)}</div>'
    elif kind == "page":
        body = f'<div class="wrap"><article class="prose prose--page{" prose--wide" if "wide" in page else ""}">{body}</article></div>'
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
<meta name="theme-color" content="{COLORS['accent']}">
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
{text_card(page)}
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
        print(f"PREVIEW ONLY: set {' and '.join(MISSING)} in site.json. No wrangler.jsonc, so nothing deploys.")
    if re.search(r"555-?01\d\d$", PHONE):
        print("Note: phone is still the fictional 555-01xx placeholder.")
    print(f"Next: python3 tools/site-kit/audit.py {DOMAIN}")


if __name__ == "__main__":
    main()
