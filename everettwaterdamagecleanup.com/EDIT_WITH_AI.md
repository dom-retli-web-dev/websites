# Editing this site

`public/` is generated. Edit `content/` or `site.json`, then run:

```bash
python3 everettwaterdamagecleanup.com/build.py && python3 tools/site-kit/audit.py everettwaterdamagecleanup.com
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

Search counts are monthly searches inside Everett from the niche check (December 2026), so treat them as rough.

| Page | Owns |
| --- | --- |
| `/` | water damage restoration everett (50), water damage everett (20), water damage restoration / cleanup / repair near me (210 / 70 / 50) as seen from Everett |
| `/water-removal-drying` | water removal (10), water extraction, structural drying everett |
| `/water-damage-repair` | water damage repair (20), drywall and floor repair after water damage |
| `/flooded-basement-cleanup` | flooded basement cleanup, crawl space water, flood damage restoration (10) |
| `/burst-pipe-water-damage` | burst pipe, frozen pipe, washer and water heater leak cleanup |
| `/ceiling-water-damage` | ceiling water damage, roof leak water damage |
| `/sewage-backup-cleanup` | sewage backup cleanup everett, basement floor drain backup |
| `/mold-after-water-damage` | mold removal after water damage everett |
| `/water-damage-restoration-<town>-wa` | water damage restoration in that town (Marysville, Lake Stevens, Snohomish, Mukilteo, Mill Creek, Lynnwood) |
| `/what-to-do-when-your-house-floods` | what to do when your house floods |
| `/everett-sewer-backups-backwater-valves` | everett sewer backup, backwater valve program |
| `/water-damage-insurance-claims-washington` | water damage insurance claim washington |
| `/hiring-a-water-damage-contractor-washington` | how to check / hire a water damage contractor in washington |
| `/asbestos-wet-drywall-everett` | asbestos survey before removing wet drywall, popcorn ceiling water damage |

No town page for the main city: the homepage is that page. Only towns where the pay-per-call network pays get a page.

## Washington wording (this site differs from the template on purpose)

Washington makes it a crime for an unregistered business to advertise or offer contractor work (RCW 18.27.020
and 18.27.100), so this site uses the fuller referral wording everywhere:

- The site says plainly that it connects people with independent local contractors and does not do the work.
  Never write that it cleans, dries, repairs, has crews or technicians, or is licensed, registered, bonded or
  insured. Never "call us" about the work itself: "call {{phone}} to reach a local contractor".
- `build.py` was changed from the template for this: footer note ("a referral service, not a contractor"),
  form fine print, sidebar card, call-to-action band, button labels, and the fourth trust badge
  ("It goes to an independent contractor"). Keep them if the kit's template is copied over again.
- "Referral service" may appear on the homepage intro, About, How It Works, FAQ and legal pages.
- Never offer to handle, negotiate or settle insurance claims (only licensed public adjusters may).
- Before launch the owner should confirm the wording with Washington Labor and Industries.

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
