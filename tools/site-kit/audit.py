#!/usr/bin/env python3
"""SEO, copy and compliance audit for a built local service site. Python 3 standard library only.

    python3 tools/site-kit/audit.py cypressroofingtx.com

Reads <site>/public (and <site>/content and <site>/site.json when they exist). Prints ERRORS (fix before
launch), WARNINGS (fix unless there is a good reason) and a page table. Exit code 1 if there are errors.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent

WORD_TARGETS = {"home": 1500, "service": 700, "area": 450, "guide": 550}
REQUIRED_PAGES = ["index", "about", "contact", "estimate", "thank-you", "404", "privacy-policy", "terms",
                  "how-your-request-works", "services", "service-areas"]
# Never on the site: implies the referral service does the work, or claims nobody can back up.
BANNED = [r"\bour (crews?|technicians?|roofers?|plumbers?|installers?|team|workmanship)\b",
          r"\bwe (install|repair|replace|fix|inspect) (your|the|roofs?|homes?)\b",
          r"\bget connected\b", r"\baward[- ]winning\b", r"\b(5|five)[- ]star\b", r"\bA\+ rat",
          r"\bsatisfaction guaranteed\b", r"#1\b", r"\bnumber one\b", r"\bfamily[- ]owned\b",
          r"\byears of experience\b", r"\btestimonials?\b", r"\blorem\b"]
FILLER = [r"\bpremier\b", r"\btop[- ]notch\b", r"\bseamless(ly)?\b", r"\bunparalleled\b", r"\bworld[- ]class\b",
          r"\bbest[- ]in[- ]class\b", r"\bcutting[- ]edge\b", r"\bstate[- ]of[- ]the[- ]art\b",
          r"\bsecond to none\b", r"\blook no further\b", r"\bhassle[- ]free\b", r"\bone[- ]stop\b",
          r"\btrusted (local )?experts?\b", r"\bunmatched\b"]
# First-person credentials the referral site cannot back up ("we are licensed", "our certified installers").
CLAIMS = [r"\b(we|we're|we are|our)\b[^.]{0,40}\b(licensed|insured|bonded|certified|guarantee[ds]?)\b",
          r"\blicensed,? (bonded,? )?(and|&) insured\b", r"\bfully (licensed|insured|bonded)\b"]
# Call-hours promises. True only when the pay-per-call network answers 24/7 (site.json calls_24_7).
HOURS_CLAIM = (r"24/7|24 hours a day, 7 days|\b(call|calls|answer\w*|available|open|reach)\b[^.]{0,30}"
               r"\b(24 hours|around the clock|day or night|nights and weekends)")
UTILITY = {"privacy-policy", "terms", "accessibility", "contact", "404", "thank-you", "estimate"}
# Pages for visitors, not for search. Kept out of Google so they don't show up in place of the service pages.
LEGAL = {"privacy-policy", "terms", "terms-conditions", "accessibility", "disclaimer", "complaints-policy",
         "referral-marketing-disclosure"}
REFERRAL_OK = {"about", "how-your-request-works", "terms", "privacy-policy", "faq"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta = {}
        self.links = []          # (href, rel)
        self.canonical = None
        self.h1 = []
        self.imgs = []           # attrs dicts
        self.jsonld = []
        self.tels = []           # (href, class, text)
        self.text = {"main": [], "footer": [], "article": [], "copy": []}   # copy: main without customer reviews
        self.hrefs_article = []
        self.forms = []
        self._stack = []
        self._in = defaultdict(int)
        self._cur_tel = None
        self._capture = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("main", "footer", "article", "script", "style", "title", "h1", "noscript"):
            self._in[tag] += 1
        if tag == "blockquote" and "review" in a.get("class", "").split():
            self._in["review"] += 1
        if tag == "script" and a.get("type") == "application/ld+json":
            self._capture = []
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
            if self._in["article"]:
                self.hrefs_article.append(a["href"])
            if a["href"].startswith("tel:"):
                self._cur_tel = [a["href"], a.get("class", ""), ""]
        if tag == "img":
            a["_in_main"] = bool(self._in["main"])
            self.imgs.append(a)
        if tag == "form":
            self.forms.append(a)
        if tag == "h1":
            self.h1.append("")

    def handle_endtag(self, tag):
        if tag in self._in and self._in[tag]:
            self._in[tag] -= 1
        if tag == "blockquote" and self._in["review"]:
            self._in["review"] -= 1
        if tag == "script" and self._capture is not None:
            self.jsonld.append("".join(self._capture))
            self._capture = None
        if tag == "a" and self._cur_tel:
            self.tels.append(tuple(self._cur_tel))
            self._cur_tel = None

    def handle_data(self, data):
        if self._capture is not None:
            self._capture.append(data)
            return
        if self._in["title"]:
            self.title += data
        if self._in["script"] or self._in["style"]:
            return
        if self._in["h1"] and self.h1:
            self.h1[-1] += data
        if self._cur_tel:
            self._cur_tel[2] += data
        for zone in ("main", "footer", "article"):
            if self._in[zone]:
                self.text[zone].append(data)
        if self._in["main"] and not self._in["review"]:
            self.text["copy"].append(data)

    def words(self, zone):
        return " ".join(" ".join(self.text[zone]).split())


def luminance(hex_color):
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    channels = []
    for i in (0, 2, 4):
        c = int(hex_color[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def shingles(text, n=5):
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def last_changed(path):
    """Date a file last changed: today if it has uncommitted edits, else its last commit date.
    None when git can't say (not a repo, never committed and not on disk)."""
    def git(*args):
        r = subprocess.run(["git", "-C", str(path.parent), *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    if not path.exists():
        return None
    status = git("status", "--porcelain", "--", path.name)
    if status is None:
        return None
    if status:
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs", "--", path.name) or None


def front_matter(content_dir):
    out = {}
    if not content_dir.is_dir():
        return out
    for f in content_dir.glob("*.html"):
        raw = f.read_text(encoding="utf-8")
        if "\n---\n" not in raw:
            continue
        head = raw.split("\n---\n", 1)[0]
        meta = dict(line.split(": ", 1) for line in head.strip().splitlines() if ": " in line)
        meta.setdefault("kind", "page")
        out[f.stem] = meta
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="site folder, e.g. cypressroofingtx.com")
    args = ap.parse_args()
    site = Path(args.site)
    if not site.is_absolute() and not site.exists():
        site = REPO / args.site
    public = site / "public"
    if not public.is_dir():
        sys.exit(f"No public/ folder in {site}. Build first.")
    cfg = json.loads((site / "site.json").read_text()) if (site / "site.json").exists() else {}
    fm = front_matter(site / "content")
    # A real contractor's own site ("business_type": "owner"), not a referral site: they do the work, so the
    # referral wording, schema and How It Works page don't apply, and real customer reviews stay word for word.
    owner = cfg.get("business_type") == "owner"
    domain = cfg.get("domain") or site.name
    base = f"https://{domain}"

    errors, warnings = [], []
    def err(page, msg): errors.append((page, msg))
    def warn(page, msg): warnings.append((page, msg))

    pages = {}
    for f in sorted(public.glob("*.html")):
        p = Page()
        p.raw = f.read_text(encoding="utf-8")
        p.feed(p.raw)
        pages[f.stem] = p
    for req in REQUIRED_PAGES:
        if req not in pages and not (owner and req == "how-your-request-works"):
            err(req, "required page is missing")

    def kind_of(slug, p):
        if slug in fm:
            return fm[slug].get("kind", "page")
        if slug == "index":
            return "home"
        blob = " ".join(p.jsonld)
        if '"Article"' in blob:
            return "guide"
        if '"Service"' in blob:
            return "service"
        return "page"

    indexable = {s: p for s, p in pages.items() if "noindex" not in p.meta.get("robots", "")}
    titles, descs = defaultdict(list), defaultdict(list)
    site_names = defaultdict(set)   # where the name is said -> the names used
    org_types, provider_pages = set(), []
    phone_numbers = set()
    photo_files = set()
    rows = []

    for slug, p in pages.items():
        kind = kind_of(slug, p)
        is_idx = slug in indexable
        title = " ".join(p.title.split())
        desc = p.meta.get("description", "")
        main_text = p.words("main")
        article = p.words("article") or main_text
        wc = len(article.split()) if kind != "home" else len(main_text.split())

        # head
        if not title:
            err(slug, "no <title>")
        elif is_idx:
            titles[title].append(slug)
            if len(title) > 65:
                err(slug, f"title is {len(title)} characters; Google cuts it near 60: {title}")
            elif len(title) > 60 or len(title) < 30:
                warn(slug, f"title is {len(title)} characters (aim for 30 to 60): {title}")
        if is_idx:
            if not desc:
                err(slug, "no meta description")
            else:
                descs[desc].append(slug)
                if (len(desc) < 70 or len(desc) > 175) and slug not in UTILITY:
                    err(slug, f"meta description is {len(desc)} characters (aim for 120 to 160)")
                elif len(desc) < 115 or len(desc) > 160:
                    warn(slug, f"meta description is {len(desc)} characters (aim for 120 to 160)")
            want = base + ("/" if slug == "index" else f"/{slug}")
            if p.canonical != want:
                err(slug, f"canonical is {p.canonical!r}, expected {want}")
            for og in ("og:title", "og:description", "og:url", "og:image"):
                if og not in p.meta:
                    warn(slug, f"missing {og}")
        if len(p.h1) != 1:
            err(slug, f"{len(p.h1)} H1 tags (need exactly one)")
        h1 = " ".join(p.h1[0].split()) if p.h1 else ""

        # schema
        org_phone = None
        for block in p.jsonld:
            try:
                data = json.loads(block)
            except json.JSONDecodeError as e:
                err(slug, f"JSON-LD does not parse: {e}")
                continue
            blob = json.dumps(data)
            if "aggregateRating" in blob or '"Review"' in blob:
                err(slug, "schema has ratings or reviews; never mark up reviews the site cannot show as real")
            if '"FAQPage"' in blob:
                warn(slug, "FAQPage schema: Google only shows FAQ rich results for government and health sites")
            for node in data.get("@graph", [data]):
                if str(node.get("@id", "")).endswith("#organization"):
                    org_phone = node.get("telephone")
                    site_names["Organization schema name"].add(node.get("name"))
                    if owner and node.get("@type") == "Organization":
                        warn(slug, "schema says Organization; a contractor's own site can name its trade (HVACBusiness, Plumber...)")
                    elif not owner and node.get("@type") != "Organization":
                        org_types.add(str(node.get("@type")))
                    # a contractor who works at customers' homes may name his town, but not his street
                    if "address" in node and not (owner and "streetAddress" not in node["address"]):
                        warn(slug, "schema has an address; a service-area business should not publish one")
                elif str(node.get("@id", "")).endswith("#website"):
                    site_names["WebSite schema name"].add(node.get("name"))
                elif not owner and node.get("@type") == "Service" and "provider" in node:
                    provider_pages.append(slug)
        if is_idx and not p.jsonld:
            err(slug, "no JSON-LD schema")

        # phone links
        for href, cls, text in p.tels:
            phone_numbers.add(href)
            if "wc-phone" not in cls.split():
                warn(slug, f"tel link without class wc-phone (call tracking hook): {href}")
            digits = re.sub(r"\D", "", href)[-10:]
            if digits not in re.sub(r"\D", "", text) and "Call" not in text and text.strip():
                warn(slug, f"tel link text {text.strip()!r} does not show its number {href}")
        if org_phone and p.tels and org_phone not in {h[4:] for h, _, _ in p.tels}:
            err(slug, f"schema telephone {org_phone} differs from the page's tel links")

        # links and images
        for href in p.links:
            if href.startswith(("http://", "https://")) and domain in href:
                if href.startswith("http://"):
                    err(slug, f"insecure internal link {href}")
                href = re.sub(rf"^https?://{re.escape(domain)}", "", href) or "/"
            elif href.startswith("http://"):
                warn(slug, f"insecure external link {href}")
            if not href.startswith("/") or href.startswith("//"):
                continue
            path = href.split("#")[0].split("?")[0]
            if path.endswith(".html"):
                err(slug, f"internal link with .html: {href}")
            target = path.strip("/") or "index"
            if not ((public / target).exists() or (public / f"{target}.html").exists()):
                err(slug, f"broken internal link {href}")
        for img in p.imgs:
            src = img.get("src", "").split("?")[0]
            if src.startswith("/") and not (public / src.lstrip("/")).exists():
                err(slug, f"image file missing: {src}")
            if "alt" not in img:
                err(slug, f"image without alt attribute: {src}")
            decorative = "hero__art" in img.get("class", "") or "logo" in src or not img["_in_main"]
            if img.get("alt", "") == "" and not decorative:
                warn(slug, f"content image with empty alt: {src}")
            if not img.get("width") or not img.get("height"):
                err(slug, f"image without width and height (causes layout shift): {src}")
            if img["_in_main"] and img.get("fetchpriority") != "high" and img.get("loading") != "lazy":
                warn(slug, f"below-the-fold image without loading=lazy: {src}")
            name = src.rsplit("/", 1)[-1]
            if re.search(r"\.(jpe?g|webp|png|avif)$", name) and not re.search(r"^(og|logo|apple-touch|favicon)", name) \
                    and "diagram" not in name and img["_in_main"] or "hero__art" in img.get("class", ""):
                photo_files.add(name)
            if re.search(r"\b(img|image|photo|dsc|screenshot)[-_]?\d+", name, re.I):
                warn(slug, f"image file name says nothing about the picture: {name}")

        # copy rules
        copy = p.words("copy") if owner else main_text
        visible = copy + " " + p.words("footer")
        if "—" in visible or "–" in visible:
            err(slug, "em or en dash in the copy (use a comma, colon or new sentence)")
        if "!" in visible:
            err(slug, "exclamation mark in the copy")
        raw = (public / f"{slug}.html").read_text(encoding="utf-8")
        todos = len(re.findall(r"\bTODO\b", raw))
        if todos:
            err(slug, f"{todos} TODO marker(s) left (title, description, alt text or body)")
        for pat in BANNED:
            hits = list(re.finditer(pat, visible, re.I))
            if hits:
                m = hits[0]
                err(slug, f"banned phrase x{len(hits)}: ...{visible[max(0, m.start() - 40):m.end() + 40]}...")
        service_words = " ".join(n for _, n in cfg.get("services", [])).lower()
        for pat in FILLER:
            hits = [m.group(0) for m in re.finditer(pat, visible, re.I) if m.group(0).lower() not in service_words]
            if hits:
                warn(slug, f"filler word x{len(hits)}: {hits[0]!r}")
        for pat in CLAIMS:
            for m in re.finditer(pat, copy, re.I):
                if not re.search(r"\b(not|never|no)\b", m.group(0), re.I):
                    warn(slug, f"credential claim the site cannot back up: ...{copy[max(0, m.start() - 30):m.end() + 30]}...")
        prices = [copy[max(0, m.start() - 30):m.end() + 20] for m in re.finditer(r"\$\s?\d", copy)]
        if prices:
            warn(slug, f"{len(prices)} dollar figure(s); each must be sourced (law, example math), never an invented price. First: ...{prices[0]}...")
        if not cfg.get("calls_24_7"):
            m = re.search(HOURS_CLAIM, visible, re.I)
            if m:
                err(slug, f"claims round-the-clock calls: ...{visible[max(0, m.start() - 40):m.end() + 30]}... "
                          "Only when the network's call hours are 24/7 (then set calls_24_7 in site.json); "
                          "for drying equipment say 'around the clock'")
        if slug not in REFERRAL_OK and re.search(r"\breferral service\b", main_text, re.I):
            warn(slug, "says 'referral service' in the page body; keep it low-key (footer, About, How it works)")
        footer = p.words("footer").lower()
        if not owner and "referral" not in footer and "independent" not in footer and slug != "404":
            err(slug, "footer never says that independent contractors give the estimates and do the work")
        if p.meta.get("og:site_name"):
            site_names["og:site_name"].add(p.meta["og:site_name"])
        mark = re.search(r'class="brand"[^>]*>.*?<strong>(.*?)</strong>', p.raw, re.S)
        if mark:
            site_names["header name"].add(" ".join(re.sub(r"<[^>]+>", "", mark[1]).split()))

        # depth and keyword placement
        town = fm.get(slug, {}).get("town") or cfg.get("city", "")
        if kind in WORD_TARGETS and wc < WORD_TARGETS[kind]:
            warn(slug, f"{wc} words of main content; aim for at least {WORD_TARGETS[kind]} for a {kind} page")
        if kind in ("service", "area", "home") and town:
            # The place must be in the part Google matches first, not only in a brand after " | ".
            # "Southeast Michigan" (city_is_region) already says the state.
            region = cfg.get("city_is_region") and town == cfg.get("city")
            place = f"{town}, {cfg['state_abbr']}" if cfg.get("state_abbr") and not region else town
            if place.lower() not in title.split(" | ")[0].lower():
                err(slug, f'title must say "{place}" before any " | ": {title}')
            if town.lower() not in h1.lower():
                warn(slug, f"H1 does not name {town}")
        if kind in ("service", "area"):
            internal = {h for h in p.hrefs_article if h.startswith("/") and not h.startswith("/assets")}
            if len(internal) < 3:
                warn(slug, f"article body links to {len(internal)} other pages; aim for 3 or more contextual links")
        rows.append((slug, kind, wc, len(title), len(desc), "noindex" if not is_idx else ""))

    # site-wide
    for t, slugs in titles.items():
        if len(slugs) > 1:
            err(", ".join(slugs), f"duplicate title: {t}")
    for d, slugs in descs.items():
        if len(slugs) > 1:
            err(", ".join(slugs), f"duplicate meta description: {d[:60]}...")
    if org_types:
        warn("site", f"schema calls the site a {', '.join(sorted(org_types))}; it arranges the work, so use Organization "
                     "(Google: never misrepresent your ownership, affiliation or primary purpose)")
    if provider_pages:
        warn("site", f"Service schema names the site as provider on {len(provider_pages)} pages; use broker (it arranges the work)")
    # Google picks the site name shown in results from these; they must agree word for word.
    names = {n for found in site_names.values() for n in found if n}
    if len(names) > 1:
        detail = "; ".join(f"{where}: {' / '.join(sorted(n for n in found if n))}" for where, found in sorted(site_names.items()))
        err("site", f"the site's name differs between places ({detail}); use one name everywhere")
    if len(phone_numbers) > 1:
        err("site", f"more than one phone number in tel links: {sorted(phone_numbers)}")
    if any(re.search(r"555-?01\d\d$", re.sub(r"\D", "-", n)) or n.endswith("5550100") for n in phone_numbers):
        warn("site", "phone is still a 555-01xx placeholder")
    if len(photo_files) < 5:
        warn("site", f"{len(photo_files)} photos used ({', '.join(sorted(photo_files)) or 'none'}); aim for 5 or 6 real photos")
    # Free-license stand-ins until the owner sends their own photos (images.md, "Placeholder photos").
    placeholders = cfg.get("placeholder_photos", [])
    in_use = [n for n in placeholders if n in photo_files]
    if in_use:
        warn("site", f"{len(in_use)} placeholder photo(s) still to be replaced with the owner's: {', '.join(in_use)}")
    gone = [n for n in placeholders if n not in photo_files]
    if gone:
        warn("site", f"site.json placeholder_photos lists {', '.join(gone)}, which no page shows; take them off the list")
    for img in sorted((public / "assets" / "images").glob("*")):
        size = img.stat().st_size // 1024
        if img.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and size > 400:
            warn("site", f"{img.name} is {size} KB; resize to 1200 to 1600 px wide and compress")

    areas = [s for s, p in pages.items() if kind_of(s, p) == "area"]
    services = [s for s, p in pages.items() if kind_of(s, p) == "service"]
    if not 5 <= len(services) <= 7:
        warn("site", f"{len(services)} service pages; the plan is 5 or 6")
    if not 4 <= len(areas) <= 7:
        warn("site", f"{len(areas)} town pages; the plan is 5 or 6")
    sh = {s: shingles(pages[s].words("article")) for s in areas}
    for i, a in enumerate(areas):
        for b in areas[i + 1:]:
            if sh[a] and sh[b]:
                overlap = len(sh[a] & sh[b]) / len(sh[a] | sh[b])
                if overlap > 0.35:
                    err(f"{a}, {b}", f"town pages share {overlap:.0%} of their wording; rewrite one with its own local facts")
                elif overlap > 0.18:
                    warn(f"{a}, {b}", f"town pages share {overlap:.0%} of their wording")

    sitemap = public / "sitemap.xml"
    if not sitemap.exists():
        err("sitemap.xml", "missing")
    else:
        sm = sitemap.read_text()
        locs = re.findall(r"<loc>([^<]+)</loc>", sm)
        want = {base + ("/" if s == "index" else f"/{s}") for s in indexable if s != "404"}
        for u in sorted(want - set(locs)):
            err("sitemap.xml", f"indexable page missing: {u}")
        for u in sorted(set(locs) - want):
            err("sitemap.xml", f"lists a page that is missing or noindex: {u}")
        # Every lastmod must match the day that page last changed: never stale, never bumped without a change.
        kit_site = (site / "content").is_dir()
        try:
            recorded = json.loads((site / "page-dates.json").read_text())
        except (OSError, ValueError):
            recorded = None
        for loc, lastmod in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sm):
            slug, lastmod = loc[len(base):].strip("/") or "index", lastmod[:10]
            if kit_site:
                # build.py dates pages by what the built page says (page-dates.json). A content edit
                # after that date means the site wasn't rebuilt.
                if recorded is not None and recorded.get(slug, {}).get("date") != lastmod:
                    err("sitemap.xml", f"{loc} lastmod {lastmod} does not match page-dates.json; rebuild")
                edited = last_changed(site / "content" / f"{slug}.html")
                if edited and edited > lastmod and not fm.get(slug, {}).get("updated"):
                    (warn if recorded is not None else err)(
                        "sitemap.xml", f"content/{slug}.html changed on {edited}, after its date {lastmod}; rebuild")
                continue
            changed = last_changed(public / f"{slug}.html")
            if not changed:
                continue
            if lastmod < changed:
                err("sitemap.xml", f"{loc} lastmod {lastmod} is older than the page's last change {changed}; "
                                   "set it to the date the page changed")
            elif lastmod > changed:
                warn("sitemap.xml", f"{loc} lastmod {lastmod} is newer than the page's last change {changed}; "
                                    "only change it when the page changes")
    robots = public / "robots.txt"
    if not robots.exists() or "Sitemap:" not in robots.read_text():
        err("robots.txt", "missing, or does not point to the sitemap")
    elif re.search(r"^Disallow:\s*/\s*$", robots.read_text(), re.M):
        err("robots.txt", "blocks the whole site")
    if "404" in pages and "noindex" not in pages["404"].meta.get("robots", ""):
        err("404", "404 page should be noindex")
    for slug in sorted(LEGAL & set(indexable)):
        warn(slug, "legal page is open to Google; add `noindex: yes` so it doesn't compete with the service pages")
    est = pages.get("estimate")
    if est and not any("formspree.io" in f.get("action", "") for f in est.forms):
        warn("estimate", "form is not live (no Formspree action yet)")
    if owner and not cfg.get("license_number"):
        warn("site", "license_number is empty in site.json; many states ban advertising contractor work without a license")
    if not (site / "wrangler.jsonc").exists():
        needs = "form_endpoint and license_number" if owner else "form_endpoint"
        warn("site", f"no wrangler.jsonc, so this folder will not deploy (set {needs} in site.json)")

    colors = cfg.get("colors")
    if colors:
        pairs = [("white text on brand", "#ffffff", colors["brand"]),
                 ("button text on accent", colors["on_accent"], colors["accent"]),
                 ("accent_ink on white", colors["accent_ink"], "#ffffff"),
                 ("link on white", colors["link"], "#ffffff"),
                 ("ink_soft on white", colors["ink_soft"], "#ffffff"),
                 ("ink_soft on cream", colors["ink_soft"], colors["cream"]),
                 ("link on cream", colors["link"], colors["cream"]),
                 ("hero eyebrow (accent on brand)", colors["accent"], colors["brand"])]
        for name, fg, bg in pairs:
            ratio = contrast(fg, bg)
            if ratio < 4.5:
                err("colors", f"{name} contrast is {ratio:.1f}:1; WCAG AA needs 4.5:1")

    # report
    print(f"Audit of {site.name}: {len(pages)} pages\n")
    print(f"{'page':38} {'kind':8} {'words':>6} {'title':>6} {'desc':>5}")
    for slug, kind, wc, tl, dl, note in sorted(rows, key=lambda r: ("home service area guide page".split().index(r[1]) if r[1] in "home service area guide page" else 9, r[0])):
        print(f"{slug:38} {kind:8} {wc:6} {tl:6} {dl:5} {note}")
    for label, items in (("ERRORS", errors), ("WARNINGS", warnings)):
        print(f"\n{label} ({len(items)})")
        for page, msg in items:
            print(f"  [{page}] {msg}")
    print("\nResult:", "FAIL, fix the errors above" if errors else "PASS" + (" with warnings" if warnings else ""))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
