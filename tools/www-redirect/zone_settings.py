#!/usr/bin/env python3
"""Zone settings for every site's domain, so a new site needs no clicks in the Cloudflare dashboard.

1. Always Use HTTPS: Cloudflare 301-redirects http:// to https:// before a request reaches a Worker.
2. Crawler Hints: Cloudflare tells Bing, Yandex and the other IndexNow search engines when a page
   changes (a cache miss after a deploy), so they recrawl it sooner. Cloudflare documents only the
   dashboard toggle; this uses the flag behind it. If Cloudflare refuses, the job prints a warning
   with the dashboard steps and carries on.
3. Email spoofing records, for domains that never send email: an SPF record and a DMARC record with
   p=reject, so mail servers reject anyone faking mail from the domain. The SPF record is the one
   Cloudflare Email Routing itself adds, so forwarding contact@<domain> to an inbox still works.
   Existing records are never changed. A domain is skipped when it is in SENDS_EMAIL, when its mail
   goes somewhere other than Cloudflare Email Routing, or when its SPF record allows other senders.

The domains are the same ones make_config.py gives a www. redirect. Only what is missing or off is
changed, so running this again changes nothing.

The deploy workflow runs it. It needs CLOUDFLARE_API_TOKEN with the Zone permissions "Zone: Read",
"Zone Settings: Edit" and "DNS: Edit" (see README.md). CLOUDFLARE_ACCOUNT_ID, if set, limits the
zone lookup to that account.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from make_config import site_domains

API = "https://api.cloudflare.com/client/v4"

# Domains whose own code sends mail from the domain. They keep whatever SPF and DMARC they have.
SENDS_EMAIL = {
    "roccoboni.com",  # its contact form Worker sends through Cloudflare Email Routing
}

# Cloudflare Email Routing's own SPF record. Email Routing only receives, so the domain still sends
# nothing; DMARC p=reject below is what makes receivers reject forged mail.
EMAIL_ROUTING_SPF = "v=spf1 include:_spf.mx.cloudflare.net ~all"
SPF_OK_TERMS = {"v=spf1", "include:_spf.mx.cloudflare.net", "~all", "-all", "?all"}
DMARC = "v=DMARC1; p=reject; sp=reject; adkim=s; aspf=s"
RECORD_COMMENT = "Added by tools/www-redirect/zone_settings.py: the site sends no email"

PERMISSION_HINT = {
    "https": '"Zone Settings: Edit"',
    "email": '"DNS: Edit"',
}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


def call(method, path, body=None):
    request = urllib.request.Request(
        API + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['CLOUDFLARE_API_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response).get("result")
    except urllib.error.HTTPError as err:
        try:
            errors = json.load(err).get("errors") or []
        except ValueError:
            errors = []
        raise ApiError(err.code, "; ".join(e.get("message", "") for e in errors) or err.reason) from None


def find_zone(domain):
    """The zone a domain belongs to: try example.com for shop.example.com, and so on."""
    labels = domain.split(".")
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    for i in range(len(labels) - 1):
        query = {"name": ".".join(labels[i:])}
        if account:
            query["account.id"] = account
        zones = call("GET", "/zones?" + urllib.parse.urlencode(query))
        if zones:
            return zones[0]
    return None


def always_https(zone):
    path = f"/zones/{zone['id']}/settings/always_use_https"
    if call("GET", path)["value"] == "on":
        print(f"{zone['name']}: Always Use HTTPS already on")
    else:
        call("PATCH", path, {"value": "on"})
        print(f"{zone['name']}: turned Always Use HTTPS on")


def crawler_hints(zone):
    """Never fails the job: the flag is undocumented, so a refusal becomes a warning."""
    path = f"/zones/{zone['id']}/flags/products/cache"
    try:
        flags = call("GET", path)
        if isinstance(flags, dict) and flags.get("crawlhints_enabled") is True:
            print(f"{zone['name']}: Crawler Hints already on")
            return
    except ApiError:
        pass  # reading may be refused even where writing works; try the change anyway
    try:
        call("POST", path + "/changes", {"feature": "crawlhints_enabled", "value": True})
        print(f"{zone['name']}: turned Crawler Hints on")
    except ApiError as err:
        print(f"::warning::{zone['name']}: Cloudflare refused to turn Crawler Hints on ({err}). "
              "Turn it on in the dashboard: the domain → Caching → Configuration → Crawler Hints.")


def txt_value(record):
    """A TXT record's text, without the quotes Cloudflare may store around each part."""
    content = record.get("content", "").strip()
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', content)
    return "".join(parts) if parts else content


def records(zone, record_type, name):
    query = urllib.parse.urlencode({"type": record_type, "name": name, "per_page": 100})
    return call("GET", f"/zones/{zone['id']}/dns_records?{query}") or []


def add_txt(zone, name, value):
    call("POST", f"/zones/{zone['id']}/dns_records", {
        "type": "TXT", "name": name, "content": f'"{value}"', "ttl": 1, "comment": RECORD_COMMENT,
    })


def email_records(zone):
    name = zone["name"]
    if name in SENDS_EMAIL:
        print(f"{name}: sends email (SENDS_EMAIL), SPF and DMARC left as they are")
        return

    elsewhere = [r["content"] for r in records(zone, "MX", name)
                 if not r["content"].rstrip(".").lower().endswith(".mx.cloudflare.net")]
    if elsewhere:
        print(f"{name}: its mail goes to {', '.join(elsewhere)}, so it may send email; "
              "SPF and DMARC left as they are")
        return

    spf = [v for v in map(txt_value, records(zone, "TXT", name)) if v.lower().startswith("v=spf1")]
    if len(spf) > 1:
        print(f"::warning::{name}: has {len(spf)} SPF records, which breaks SPF. Keep one in the dashboard "
              "(the domain → DNS → Records). DMARC left as it is.")
        return
    if spf:
        others = [t for t in spf[0].split() if t.lower() not in SPF_OK_TERMS]
        if others:
            print(f"{name}: its SPF record allows other senders ({' '.join(others)}), "
                  "so DMARC is left as it is")
            return
        print(f"{name}: SPF already set")
    else:
        add_txt(zone, name, EMAIL_ROUTING_SPF)
        print(f"{name}: added SPF record ({EMAIL_ROUTING_SPF})")

    dmarc_name = f"_dmarc.{name}"
    if any(v.lower().startswith("v=dmarc1") for v in map(txt_value, records(zone, "TXT", dmarc_name))):
        print(f"{name}: DMARC already set")
    else:
        add_txt(zone, dmarc_name, DMARC)
        print(f"{name}: added DMARC record ({DMARC})")


def main():
    if not os.environ.get("CLOUDFLARE_API_TOKEN"):
        sys.exit("CLOUDFLARE_API_TOKEN is not set.")

    failed = False
    done = set()
    for domain in sorted(site_domains()):
        try:
            zone = find_zone(domain)
        except ApiError as err:
            print(f"::error::{domain}: {err}. The API token needs the Zone permission \"Zone: Read\" "
                  "(README.md, One-time setup).")
            failed = True
            continue
        if zone is None:
            print(f"::error::{domain}: no Cloudflare zone found. Add the domain to Cloudflare first.")
            failed = True
            continue
        if zone["id"] in done:
            continue
        done.add(zone["id"])

        for task, run in (("https", always_https), ("email", email_records)):
            try:
                run(zone)
            except ApiError as err:
                hint = ""
                if err.status in (401, 403):
                    hint = (f" The API token needs the Zone permission {PERMISSION_HINT[task]}"
                            " (README.md, One-time setup).")
                print(f"::error::{zone['name']}: {err}.{hint}")
                failed = True
        crawler_hints(zone)

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
