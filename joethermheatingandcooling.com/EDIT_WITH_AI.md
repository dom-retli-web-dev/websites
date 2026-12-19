# Editing this site

**This is a real contractor's own site, not a referral site.** Joe Therm does the work himself, so the site talks
as "I", shows his real reviews and says nothing about independent contractors. `"business_type": "owner"` in
`site.json` switches the audit to those rules. Don't carry wording over from the referral sites.

`public/` is generated. Edit `content/` or `site.json`, then run:

```bash
python3 joethermheatingandcooling.com/build.py && python3 tools/site-kit/audit.py joethermheatingandcooling.com
```

The CSS, script and images in `public/assets/` are edited directly (then rebuild, which refreshes their
cache-busting hashes). Colors live in `site.json` under `colors`; the build writes them into `style.css`.
Each page's date (sitemap `lastmod`, schema `dateModified`, guide "Updated" lines) is the day what the
built page says last changed: its words, links, schema, phone number or menus, whatever file the change
came from. Stylesheet versions, tracking scripts and the copyright year don't count. The build keeps each
page's fingerprint and date in `page-dates.json`: commit it with the site, and never edit `sitemap.xml` or
`page-dates.json` by hand. To force a date, add an `updated: YYYY-MM-DD` line to that file's front matter.

The map, the two diagrams, the logo, the favicon and the share image are drawn by `drawings.py` (run it with no
arguments for the commands). Joe's handwriting comes from `hand.py`: `{{hand:22:STILL ME}}` in a page writes
those words in marker. Don't run the kit's `make_brand_images.py` here; it would overwrite his logo.

## Going live

The build writes no `wrangler.jsonc`, so nothing deploys, until items 1 and 2 are both set.

1. License: `license_number` in `site.json`, Joe's Michigan mechanical contractor license. Michigan bans advertising
   this work without one (see RESEARCH.md). It then shows in the footer of every page, on About and in the
   permit guide.
2. Form: `form_endpoint` in `site.json` (this site's own Formspree form, sending to Joe).
3. Phone: `phone` in `site.json`. It has to ring Joe himself and **take texts with photos**: texting is the main
   button on every page, and the copy says "I answer the phone". On a phone the text buttons open a text with the
   blanks started. On a computer they open a card with the number and what to send (`text_card` in `build.py`,
   `main.js`), because a text link often does nothing there. Joe's real number went in on 2026-12-19. Test both with it.
4. Call tracking: `tracking_script` in `site.json`. A tracking number must also take texts. WhatConverts swaps
   `tel:` links; check that the `sms:` links and the number on that card change too, or texts will go to the untracked number.
5. Email: `joe@` the domain needs Cloudflare Email Routing to Joe's real inbox.
6. Build, audit, commit on `main`, push. Then the once-per-domain checklist in the repo README.

If the domain changes: rename the folder, change `domain`, `worker_name` and `email` in `site.json`, rebuild.

## Photos

Files listed under `placeholder_photos` in `site.json` are free-license stand-ins (sources in `RESEARCH.md`).
Best replacements: Joe himself (home or About), his van, and real installs, above all a mobile home furnace in its
closet. Photos of his own jobs may be captioned as his work. The stand-ins must never be. Each new photo is resized
to its slot (1200 x 800; the mobile home row is 1600 x 900), named for what it shows, given new alt text, and the
placeholder is deleted and taken off the list.

## Reviews

They live in `site.json` under `reviews` and go on a page with `{{review:robert}}`. Word for word, always. Add a new
one only when Joe sends it, with the name and date, plus a `notable` list if the customer ticked any (shown as
"Stood out: punctuality, communication, pricing"). `{{review_count}}` counts the ones on the site. Each shows as a white card with a thin blue line: the
customer's initial, name and date on top, then their words in quotes. No red or pink, which looked like an error
message (owner's note, 2026-12-19). No review or rating schema (Google doesn't allow a business to mark up reviews about
itself on its own site).

All of them are from Facebook Marketplace, where Joe advertises: 4.9 stars, 21 reviews, "Highly rated" (from the owner,
2026-12-19). It's in `site.json` under `rating` and shows in the hero of the home, service and town pages, on About and
on the reviews page. Always give the count and the source with it. When the number changes, update `stars`, `count` and
`as_of` together, down as well as up. Only some of the 21 are on the site, so never write "all my reviews". Put his
Marketplace profile link in `url` and the reviews page links to it. Reviews from anywhere else need their own source
label first: the cards say "Facebook Marketplace review".

## Joe's preview link

Joe is looking at the site at https://joe-preview.domretliwebdev.workers.dev before a domain is bought (he may want a
different one). It's a noindex copy. After a change: build, then
`python3 tools/site-kit/make_preview.py joethermheatingandcooling.com joe-preview`, then the user runs
`PATH="/opt/homebrew/opt/node@24/bin:$PATH" npx wrangler deploy` in `joethermheatingandcooling.com/dist` (Node is
installed on this Mac but isn't on the PATH; the user signed wrangler in on 2026-12-19). Delete that Worker in Cloudflare after launch.

## Keyword map (one page per search intent; do not add pages that compete)

| Page | Owns |
| --- | --- |
| `/` | heating and cooling Southeast Michigan, independent HVAC contractor, Joe Therm |
| `/furnace-replacement` | furnace replacement, furnace installation |
| `/furnace-repair` | furnace repair, no heat, furnace not working |
| `/ac-installation` | AC installation, AC replacement, central air |
| `/ac-repair` | AC repair, AC blowing warm, AC recharge (section `#recharge`, no page of its own) |
| `/mobile-home-furnace-replacement` | mobile home furnace replacement, mobile home furnace repair, who works on mobile home furnaces |
| `/mobile-home-ac-installation` | mobile home AC, central air for a mobile home |
| `/beat-your-quote` | second opinion on a furnace or AC quote, beat any furnace quote |
| `/reviews` | Joe Therm reviews |
| `/heating-and-cooling-<town>-mi` (9 pages) | heating and cooling, HVAC, furnace or AC repair and replacement + that town |
| `/heating-and-cooling-downriver-mi` | heating and cooling Downriver, plus the ten Downriver towns with no page of their own |
| `/furnace-replacement-cost-michigan` | furnace cost Michigan, prices by furnace type |
| `/regular-furnace-in-mobile-home` | can you put a regular furnace in a mobile home |
| `/r22-air-conditioner-repair-or-replace` | R-22 AC repair or replace |
| `/furnace-permit-michigan` | furnace permit Michigan, who pulls it |

No service x town pages (no "furnace repair Taylor"). The town page covers every service there, so its headings must
say the words people search (furnace repair, furnace replacement, AC repair, AC installation) and its body must link to
all four service pages. The service pages link back to towns with a real reason, not a list. From the SEO audit of
2026-12-19.

Later, if it can be done well: `/central-air-cost-michigan`, before April 2027. Held back because no Michigan AC price
source good enough to quote was found. Tune-up, heat pump or ductless pages only if Joe says he does that work.

## Ask Joe (better answers here help more than more pages)

Answered 2026-12-19: based in Trenton (town only, never a street). Does AC recharges. The owner is asking him about
heat pumps and ductless.

1. Do you have your EPA Section 608 card? Federal law requires it to handle refrigerant, so it belongs on the site.
2. What exactly is the warranty: parts, labor, how long, whose? "Full" has a legal meaning in warranty ads
   (16 CFR 700.6), so swap "full warranty backing" for the real terms once known.
3. Do you charge to come look, and are estimates free?
4. Hours? Nights or weekends when there's no heat?
5. Do you do heat pumps, ductless, tune-ups, boilers or propane conversions? Westland, Ann Arbor and Wyandotte mention
   heat pumps or ductless as options.
6. Three to five quotes you beat: their price, yours, the job, the town, no names. That backs up "half" and no
   competitor can copy it.
7. Can a customer with a regular house furnace leave a review? None of the ten on the site mentions one.
8. What's the link to your Facebook Marketplace profile, and can you send the other 11 reviews? Are all 21 from heating
   and cooling work, or did you sell things there too?
9. Read the guides. They're in your name. Once you agree with them, they can say "By Joe Therm".

## Rules for any copy

- Joe does all regular heating and cooling. Mobile homes are one specialty he has real experience with, not what the
  business is. General furnace and AC work comes first on shared pages and in titles; mobile homes get their own two
  service pages, one guide, one section on the home page and a spot in the menu. Don't add more mobile home pages, and
  keep them out of town titles unless they are a big share of that town (Flat Rock, 19%). Why: RESEARCH.md.
- Joe talks, in "I". Short, plain, a little blunt. "No corporate BS" is as rough as it gets.
- Never invent anything about Joe: years in business, training, EPA card, insurance, brands he carries, job counts,
  prices. He is "based in Trenton" (given 2026-12-19); don't stretch that to born, raised or lives there. If he gives you one of those, add it here with the date.
- His offers, as given: beats any written quote or estimate; often half the price of the big companies, sometimes
  less; full warranty backing on mobile home furnaces and AC. Keep "often". Never "always half" or "lowest price
  guaranteed".
- The homepage intro is the owner's own wording (2026-12-19): "I install and fix", and it ends at "half of what the big
  names quote." Don't reword it, even for keywords.
- The homepage headline has a red marker line under "heating" and a blue one under "cooling" (owner's pick, 2026-12-19).
  `marked()` in `build.py` draws them. Keep the words black, since the owner didn't like them in color, and keep the
  lines out of the header and other headlines. Keep "heating and cooling," together on one line at every screen size
  (`.together` in the CSS). Its `nowrap` matters: without it the owner's browser split the line after "heating", though
  the built-in browser never did.
- Wherever the warranty is mentioned on an offer, say he'll show it in writing first. Federal rules want that.
- Talk about "the big companies" in general. Never name one.
- No em dashes or exclamation marks in Joe's copy (reviews keep theirs), no filler adjectives.
- A town page needs true facts about that town. No find-and-replace pages. Never tie a review to a town.
- Every fact with a date, a law or a number is in RESEARCH.md with its source. Recheck them once a year.
