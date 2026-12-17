# Editing this site

`public/` is generated. Edit `content/` or `site.json`, then run:

```bash
python3 saguarowaterdamage.com/build.py && python3 tools/site-kit/audit.py saguarowaterdamage.com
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
| `/` | water damage restoration Scottsdale AZ; restoration near me, companies, cleanup, repair |
| `/water-extraction-drying` | water extraction, water removal, drying, wet carpet |
| `/ceiling-water-damage` | ceiling water damage, leaks and stains, AC drain leaks |
| `/roof-leak-water-damage` | roof leak water damage, roof leaks in heavy rain, attic water damage, wet insulation |
| `/slab-leak-burst-pipe-water-damage` | slab leak, burst pipe water damage |
| `/flood-restoration` | flood restoration, storm and monsoon cleanup |
| `/wood-floor-water-damage` | wood floor water damage, cupped boards, cabinets |
| `/drywall-water-damage` | drywall water damage repair, wet walls |
| `/mold-remediation` | mold remediation, mold after water damage |
| `/sewage-cleanup` | sewage cleanup, sewage backup, category 3 water |
| `/water-damage-restoration-fountain-hills-az` | water damage restoration Fountain Hills |
| `/water-damage-restoration-cave-creek-az` | water damage restoration Cave Creek and Carefree |
| `/water-damage-restoration-paradise-valley-az` | water damage restoration Paradise Valley |
| `/water-damage-restoration-tempe-az` | water damage restoration Tempe |
| `/water-damage-restoration-mesa-az` | water damage restoration Mesa |
| `/water-damage-restoration-cost-scottsdale` | water damage restoration cost, ceiling, floor and drywall repair cost |
| `/water-damage-insurance-claims-arizona` | water damage insurance claim Arizona |
| `/water-leaking-from-condo-above` | water damage from condo above me, apartment flooded from upstairs |
| `/water-damage-first-hour` | what to do after water damage, emergency steps |
| `/hiring-a-water-damage-restoration-company-arizona` | how to choose a water damage restoration company in Arizona |
| `/faq` | short questions; each links to the page that owns the topic |

No town page for the main city: the homepage is that page.

## Rules for any copy

- Arizona makes it a crime to advertise contractor work without a license (A.R.S. 32-1165), so this site uses the
  fuller referral wording. Every footer says it is a referral service and not a licensed contractor. The homepage
  says it does not do the work, and so do About and How It Works. Keep those lines.
- Never write "call us" about the work itself. Write "call {{phone}} to reach a local {{pro_short}}".
- Never write that it does the work ("our crew", "our technicians", "we repair").
- The phone comes first on every page and the form second. Do not promise 24/7, day or night, or a response time.
- Say nothing about who buys the calls or what they pay beyond the one line on How It Works.
- Never add "Restoration" to the brand: Saguaro Restoration is a separate water damage company in the Phoenix area.
  The brand is always "Saguaro Water Damage". Write "water damage restoration" for the job, never as part of the name.
- Never invent reviews, ratings, licenses, awards, years in business, job counts, prices, an address, a
  founder or team member, or a company history. No BBB, Google, Angi or HomeAdvisor badges.
- The homepage trust strip (`trust_badges` in site.json) holds four true claims. "Calls answered 24/7"
  (or "day or night") goes there or anywhere else only if the call network really answers 24/7; then set
  `"calls_24_7": true`, or the audit fails.
- Plain, short sentences. No em dashes, no exclamation marks, no filler adjectives.
- A town page needs true facts about that town. No find-and-replace pages.
- Every fact with a date, a law or a number is in RESEARCH.md with its source. Recheck them once a year.
