#!/usr/bin/env python3
"""Turn on "Always Use HTTPS" in the Cloudflare zone of every site's domain.

With it on, Cloudflare 301-redirects http:// to https:// before a request reaches a Worker.
The domains are the same ones make_config.py gives a www. redirect. Only zones where the
setting is off are changed, so running this again changes nothing.

The deploy workflow runs it. It needs CLOUDFLARE_API_TOKEN, with the Zone permissions
"Zone: Read" and "Zone Settings: Edit" (see README.md). CLOUDFLARE_ACCOUNT_ID, if set,
limits the zone lookup to that account.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from make_config import site_domains

API = "https://api.cloudflare.com/client/v4"
SETTING = "always_use_https"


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
            return json.load(response)["result"]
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


def main():
    if not os.environ.get("CLOUDFLARE_API_TOKEN"):
        sys.exit("CLOUDFLARE_API_TOKEN is not set.")

    failed = False
    done = set()
    for domain in sorted(site_domains()):
        try:
            zone = find_zone(domain)
            if zone is None:
                print(f"::error::{domain}: no Cloudflare zone found. Add the domain to Cloudflare first.")
                failed = True
                continue
            if zone["id"] in done:
                continue
            done.add(zone["id"])
            path = f"/zones/{zone['id']}/settings/{SETTING}"
            if call("GET", path)["value"] == "on":
                print(f"{zone['name']}: Always Use HTTPS already on")
            else:
                call("PATCH", path, {"value": "on"})
                print(f"{zone['name']}: turned Always Use HTTPS on")
        except ApiError as err:
            hint = ""
            if err.status in (401, 403):
                hint = (" The API token needs the Zone permissions \"Zone: Read\" and"
                        " \"Zone Settings: Edit\" (README.md, One-time setup).")
            print(f"::error::{domain}: {err}.{hint}")
            failed = True

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
