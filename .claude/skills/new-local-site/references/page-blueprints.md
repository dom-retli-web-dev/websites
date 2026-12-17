# Page blueprints

Section plans and word targets for every page type. The model files are in `cypressroofingtx.com/content/`;
open the matching one before writing each page type and match its quality, not its wording. Word counts
are for the main content (what the audit measures), not nav and footer.

Site shape: homepage, 5 or 6 service pages, 5 or 6 town pages, 2 to 4 guides, FAQ, hubs (services,
service areas, guides), About, How It Works (`/how-your-request-works`), contact, estimate, thank-you, privacy, terms,
accessibility, 404. Around 25 to 30 pages. The shared pages come from the template ready to go; check
their wording fits the trade.

## Homepage (1,500 to 2,200 words). Model: `index.html`

The homepage owns "<job> <main town>", so it is the deepest page. Template sections, in order:

1. **Hero** (built from `site.json` and front matter):
   - Eyebrow: `{{trade_title}} help for {{city}} homes`.
   - H1 in two short lines, e.g. "Roofing in Cypress, TX" (the CSS caps it at 13 characters a line).
   - Lead: "{Two or three symptoms}? Tell us what is going on, and a {job} expert will follow up with
     a free estimate." {job} is the short everyday name for the work. Example: "Leaks, storm damage or
     an aging roof? Tell us what is going on, and a roofing expert will follow up with a free estimate."
   - Call button and estimate button. Under the hero, overlapping its bottom edge, the trust strip: four
     icon badges from `site.json` `trust_badges` (Free estimates / No obligation / Local to {City} /
     Call or send a request), 2 by 2 on phones.
   - Real close-up photo behind a gradient (set `hero_image`). The user rejected a hero whose overlay
     stopped short; the CSS gives even 96px padding, so don't add a fixed height.
2. **Services grid:** one card per service with one concrete sentence and an anchor like "Roof repair in Cypress".
3. **How the thing works:** the parts a homeowner never sees, with a labeled diagram (SVG) beside it.
4. **What local conditions do:** climate, soil, storms, housing age, with specifics and sources.
5. **The main decision** (repair or replace, patch or reline): a table of "what you see" against
   "often points to A / often points to B".
6. **Signs it needs attention:** two cards, from outside and from inside.
7. **Options or materials seen locally:** a comparison table (life span, strengths, watch-outs; no prices
   unless sourced).
8. **What a good estimate includes:** a checklist with a photo. Helps the homeowner compare, which is
   honest and keeps people on the page.
9. **When to schedule:** seasons, busy periods after storms, what counts as urgent.
10. **What to have ready when you call.**
11. **Before you sign a contract in {State}:** three cards (licensing, legal or insurance rule, permits or
    HOA) linking to the guides.
12. **Neighborhoods and areas we serve:** ZIP codes, named neighborhoods and roads, links to every town
    page and the service areas hub, one true sentence about when the area was built up.
13. **Getting your free estimate:** three steps (call or send the form / a local contractor follows up /
    written estimate, no obligation), then a "See how it works" link. No disclosure paragraph.
14. **Common questions:** 5 to 7 `<details>` questions people actually ask (permits, timing, emergencies,
    insurance, damage signs, inspection cost, a state-law question), each answer with a link to the
    page that goes deeper. No question about who does the work: the user had that removed.

## Service page (750 to 1,000 words). Model: `roof-repair.html`

Front matter: title, desc, h1 (`{Service} in {{city}}, {{st}}`), crumb, `kind: service`, `service_type`,
`parent: services`, `summary` (one sentence for the hub list), `lead`, `related` (3 slugs).

1. Photo with neutral caption.
2. **Signs you need this:** list with "where" labels (attic, ceiling, exterior).
3. **Common problems on {City} homes:** H3 per problem, causes and what the fix usually involves.
4. **How a visit usually goes:** numbered steps.
5. **What a good estimate says:** checklist specific to this service.
6. **{Service} in {City}: local things to know:** weather, permits, HOAs, housing age, the state rule
   that applies.
7. **When this stops making sense:** link to the alternative service (repair → replacement).
8. An optional section the competition lacks (repair after a storm, a materials table, a cost-factor list).
9. One call line: "Call {{phone}} or send a request …".
10. **{Service} questions:** 3 to 5 `<details>`.

Body links: at least 3 to other service pages, guides or town pages, in sentences.

## Town page (500 to 700 words). Model: `roofing-katy-tx.html`

Front matter: title (`{Trade} in {Town}, {ST} | {Local angle}`), desc, h1, crumb, `kind: area`, `town`,
`parent: service-areas`, `summary` with a true local angle, `lead`, `related` (services).

Every section must be true of this town and not of the others:
1. Where it is relative to the main town, ZIP codes, county, city vs unincorporated parts, housing mix.
2. **What homes in {Town} deal with:** housing age (Census), trees, soil, flooding, storms, with dates.
3. **Permits and rules:** which office, HOA prevalence, deed restrictions. Hedge where unsure
   ("check with the city before work starts").
4. **Common requests from {Town}:** links to 2 or 3 service pages with why each comes up here.
5. **Questions {Town} homeowners ask:** 2 to 4 `<details>` with local answers.
6. **What to request:** what to say when calling. Call line.

Test before moving on: replace the town name with another town's. If the page still reads true, it is
not done. The audit fails town pages that share more than 35% of their wording, and warns above 18%.

## Guide (600 to 1,000 words). Model: `roofing-insurance-claims.html`

Front matter: title (plain question or how-to with state or town), desc, h1, crumb, `kind: guide`,
`parent: guides`, `published: YYYY-MM-DD`, `summary`, `lead`, `related`.

- Opens with the answer or the rules that matter most ("Rule 1: you pay your deductible").
- Sections with steps, lists of what to read or ask, sources named or linked.
- Ends with where to get help (state agency, the right service page).
- Good guide topics: choosing a contractor in the state (licensing, contracts, red flags), insurance
  claims, HOA approval, permits, cost factors, what to do in the first hour of an emergency.

## FAQ page (600 to 900 words)

Grouped questions (the job itself, local rules, estimates and requests), each answer two to four
sentences with a link to the page with the detail. No question about who does the work: About and How It
Works answer that. No FAQPage schema.

## Hubs: services, service areas, guides

Short intro (what the list is and how to choose), the generated list (`{{service_list}}`,
`{{area_list}}`, `{{guide_list}}` use each page's `summary`), a few notes. The service areas hub names
the main town's ZIP codes and links to the homepage for it, and shows the service area map
(`images.md`, "Service area map").

## About and How It Works

From the template. About reads like a local business's About page: what the site does for
homeowners, who it serves, what to expect and why it publishes guides, ending with one quiet sentence
that the contractors are independent local businesses. Fill the TODO with two or three true sentences
about the area. No founder, team, history or "our story". How It Works keeps its URL
`/how-your-request-works` and holds the steps and the payment disclosure in full.

## Utility pages

Contact, estimate, thank-you, privacy, terms, accessibility and 404 come from the template. Check that the
trade words read naturally. The legal pages use `{{updated}}` for their date. Thank-you, 404, privacy,
terms and accessibility have `noindex: yes` in their front matter, which hides them from Google and leaves
them out of the sitemap. Keep it. Contact and estimate stay open to Google.
