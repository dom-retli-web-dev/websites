# Editing this site

`public/` is generated. Edit `content/` or the settings at the top of `build.py`, then run:

```bash
python3 cypressroofingtx.com/build.py
```

The CSS, script and images in `public/assets/` are edited directly (then rebuild, which refreshes
their cache-busting hashes). Each page's date (sitemap `lastmod`, schema `dateModified`, guide "Updated" lines) is the day what the
built page says last changed: its words, links, schema, phone number or menus, whatever file the change
came from. Stylesheet versions, tracking scripts and the copyright year don't count. The build keeps each
page's fingerprint and date in `page-dates.json`: commit it with the site, and never edit `sitemap.xml` or
`page-dates.json` by hand. To force a date, add an `updated: YYYY-MM-DD` line to that file's front matter.

## Going live

The site uses the call tracking number 346-567-0106 (set as `PHONE` in `build.py`).

1. To change it, edit `PHONE` in `build.py`, and optionally set `TRACKING_SCRIPT` (WhatConverts).
2. Build, commit, push to `main`.
3. Cloudflare → Email Routing: forward `contact@cypressroofingtx.com` to your inbox. The site
   publishes that address.
4. Do the once-per-domain checklist in the repo README (Search Console, sitemap).

## Keyword map (one page per search intent; do not add pages that compete)

| Page | Owns |
| --- | --- |
| `/` | roofing / roofer / roofing company in Cypress TX |
| `/roof-repair` | roof repair Cypress |
| `/roof-leak-repair` | roof leak repair Cypress |
| `/roof-replacement` | roof replacement Cypress |
| `/storm-damage-roof-repair` | hail and storm damage roof Cypress |
| `/roof-inspection` | roof inspection Cypress |
| `/impact-resistant-shingles` | class 4 / impact resistant shingles Cypress |
| `/metal-roofing` | metal roofing Cypress |
| `/roofing-{town}-tx` | roofing in Katy, Spring, Tomball, Jersey Village, Hockley, Waller |
| guides | Texas roof claims, HOA roof approval, choosing a roofer |

No town page for Cypress: the homepage is that page.

## Rules for any copy

- This is a referral service. Never write that it does the work ("our crew", "our roofers").
- **Texas law (Insurance Code 4102.163, ch. 707):** never offer to handle, negotiate or help manage
  an insurance claim, and never mention waiving or covering a deductible except to say it is illegal.
- Never invent reviews, ratings, licenses, awards, years in business, job counts, prices or an address.
- Plain, short sentences. No em dashes, no exclamation marks.
- A new town page needs something true about that town. No find-and-replace pages.
- Facts to recheck once a year: Harris County permit list, Tomball permit form link, TDI links,
  Property Code 202.011. Checked December 2026.
