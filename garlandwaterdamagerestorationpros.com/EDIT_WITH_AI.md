# Editing this site

`public/` is generated. Edit `content/` or `site.json`, then run:

```bash
python3 garlandwaterdamagerestorationpros.com/build.py && python3 tools/site-kit/audit.py garlandwaterdamagerestorationpros.com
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
| `/` | water damage restoration Garland TX, water damage company Garland, water damage repair Garland |
| `/water-extraction` | water extraction, water removal and drying Garland |
| `/burst-pipe-water-damage` | burst pipe and frozen pipe water damage Garland |
| `/flood-damage-cleanup` | flood damage cleanup, flooded house cleanup Garland |
| `/ceiling-water-damage` | ceiling water damage, ceiling leak and water stain on ceiling Garland |
| `/sewage-backup-cleanup` | sewage backup cleanup Garland |
| `/mold-remediation` | mold remediation and mold removal after water damage Garland |
| `/water-damage-rowlett-tx` | water damage Rowlett TX |
| `/water-damage-mesquite-tx` | water damage Mesquite TX |
| `/water-damage-richardson-tx` | water damage Richardson TX |
| `/water-damage-sachse-tx` | water damage Sachse TX |
| `/water-damage-wylie-tx` | water damage Wylie TX |
| `/water-damage-rockwall-tx` | water damage Rockwall TX |
| `/water-damage-first-steps` | what to do after water damage in your house |
| `/water-damage-insurance-texas` | water damage insurance claim Texas, is water damage covered |
| `/choosing-a-water-damage-company` | how to choose a water damage restoration company |
| `/services`, `/service-areas`, `/guides` | hub pages; they link to the pages above and own no query of their own |
| `/faq` | general water damage questions not owned by a single page |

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
