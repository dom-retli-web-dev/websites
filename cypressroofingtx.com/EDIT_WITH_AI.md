# Editing this site

`public/` is generated. Edit `content/` or the settings at the top of `build.py`, then run:

```bash
python3 cypressroofingtx.com/build.py
```

The CSS, script and images in `public/assets/` are edited directly (then rebuild, which refreshes
their cache-busting hashes). Set `UPDATED` in `build.py` when content really changes.

## Going live

The build writes `wrangler.jsonc` only when `PHONE` and `FORM_ENDPOINT` are set. Without it the
deploy workflow ignores this folder, so the placeholder number (281-555-0100) cannot go live.

1. In `build.py` set `PHONE`, `FORM_ENDPOINT` (a new Formspree form, not another site's) and
   optionally `TRACKING_SCRIPT` (WhatConverts).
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
| `/roofing-{town}-tx` | roofing in Tomball, Jersey Village, Hockley |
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
