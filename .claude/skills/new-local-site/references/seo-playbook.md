# SEO playbook for local referral sites

How these sites rank, and why each rule exists. The kit already handles most of the technical items;
this file is for making the right choices about what to write and what never to do.

## Contents
1. How a site like this wins
2. Keyword map: one page per intent
3. Titles, descriptions, H1s and URLs
4. On-page content that ranks
5. Internal linking
6. Schema (what the kit writes and what never to add)
7. Technical SEO the kit handles
8. What Google penalizes
9. Off-page: links and mentions
10. After launch: indexing and measurement

## 1. How a site like this wins

Without a Google Business Profile, these sites compete in the regular results (below the map pack) for
"<job> <town>" and "<service> <town>" searches. What moves those results:

- **Relevance:** the page clearly answers that exact search, for that exact place.
- **Helpfulness and depth:** it covers what a homeowner needs to decide and act (signs, causes, options,
  process, what the estimate should include, local rules) better than the pages already ranking.
- **Local specificity:** true details only a page about this town could have (ZIP codes, housing age,
  permit office, storm history, soil, HOAs). This is also what keeps town pages from being doorways.
- **Trust signals that are real:** a site that looks and reads like a tidy local business (one name, a
  logo, a phone and an email that work, a service area), while saying plainly who gives the estimates and
  does the work; privacy policy, consistent phone, no hype, no fake proof.
- **Clean technical base:** fast, mobile-first, crawlable, canonical, schema, sitemap.
- **Some links and mentions over time** (section 9).

An exact-match domain helps a little with click-through, not much with ranking. The content does the work.
Keep choosing keyword domains anyway: without a Google Business Profile, reviews or links, a made-up brand
name has nothing behind it, while a keyword name puts the search words in every mention and link. The
brand name is the domain's words (rules in SKILL.md, Phase 2).

## 2. Keyword map: one page per intent

Before writing, map every page to the search it owns, in the site's `EDIT_WITH_AI.md`:

| Page | Owns |
| --- | --- |
| `/` | roofer / roofing contractor / roofing company in Cypress, TX |
| `/roof-repair` | roof repair Cypress |
| `/roof-leak-repair` | roof leak repair Cypress |
| `/roofing-katy-tx` | roofer Katy TX |
| `/roofing-insurance-claims` | roof insurance claim Texas (informational) |

How to decide what gets a page:
- Search the two phrasings. If the top results are mostly the same pages, it is one intent: one page,
  with the other phrasing used in a heading or paragraph. If the results differ, it is two pages.
- Services: 5 or 6. Pick the ones with real search demand and a distinct job (repair vs replacement vs
  storm damage vs inspection vs a material). Skip services the renter likely won't do.
- Towns: 5 or 6 nearby towns with real population. More towns are not better: thin town pages dilute
  the site.
- Guides: 2 to 4 informational pages that a homeowner searches before hiring (choosing a contractor,
  insurance claims, HOA approval, permits, cost factors). They earn links and support the service pages.
- The homepage owns the main "<job> <main town>" query. That is why there is no town page for the main town.

Use the niche-check report for the job + town (`tools/niche-check/reports/`) as a starting point, but
remember its volumes are national, often counted three times over, and miss "near me" searches. Treat
them as relative, not absolute.

## 3. Titles, descriptions, H1s and URLs

**Titles** (30 to 60 characters; Google cuts near 600 pixels):
- Homepage: `{Pro} in {City}, {ST} | {Top two services}` → "Roofer in Cypress, TX | Roof Repair & Replacement"
- Service: `{Service} in {City}, {ST} | {Short differentiator}` → "Roof Leak Repair in Cypress, TX | Find the Source"
- Town: `{Trade} in {Town}, {ST} | {Local angle}` → "Roofing in Katy, TX | Hail, HOAs and Older Homes"
- Guide: a plain question or how-to with the state or town.
- Every title is unique. Put the keyword first; put the brand only on utility pages.

**Meta descriptions** (aim for 140 to 158 characters): the problem, what happens next, the town, and
"a local {pro} follows up". Unique per page. Google rewrites many of them, but a good one still lifts clicks.

**H1:** exactly one per page, naming the service or job and the town, matching the title's intent
without being a copy of it.

**URLs:** short, lowercase, hyphens, no `.html`, no dates, no town in service URLs (the whole site is
about the main town). Internal links use the clean path (`/roof-repair`). Never change a URL after launch
without a redirect.

## 4. On-page content that ranks

- **Answer first.** The lead says what the page is for and what to do. Then the detail.
- **Structure for scanning and for passage ranking:** clear H2s phrased the way people search
  ("How much of the roof needs replacing after hail?"), short paragraphs, lists, one or two tables.
- **Use the words homeowners use** and the related terms a knowledgeable page would naturally contain
  (for roofing: decking, flashing, underlayment, drip edge, ridge vent, granules, Class 4).
- **Original elements:** a decision table, a checklist of what a good estimate includes, a labeled SVG
  diagram, local data with sources. Original content beats rewritten competitor content every time.
- **Local proof without inventing:** cite the county permit office, the year of a named storm, the
  Census housing age, the city's HOA rules, with links where helpful (outbound links to official
  sources are fine and build trust).
- **Prices:** never invent. Use cost factors, or a sourced range with its source and year.
- **E-E-A-T for a referral site:** you cannot claim experience you don't have, so earn trust through
  accuracy, sources, plain disclosure, an About page whose first paragraph says what the site does, and
  updated dates. Google's helpful-content guidance says any form of deception makes a page untrustworthy
  to its systems, and the rater guidelines rate a site that hides its purpose Lowest. So the business look
  never comes from hiding who does the work: it comes from polish (name, logo, email, map, photos).
- **Freshness:** each page's sitemap `lastmod`, schema `dateModified` and "Updated" line move to the day
  the page itself changed (the build tracks this in `page-dates.json`). Recheck facts yearly and commit
  real updates; never bump dates without changing anything, and never leave a changed page on an old date.

## 5. Internal linking

- The header nav reaches Services, Service Areas, Guides, About and the estimate page from every page.
- The homepage links to every service, every town and the main guides with descriptive anchors.
- Every service page links to 3+ related pages in its body text: the related service ("if the decking
  is soft, see roof replacement"), the relevant guide, and a town page where it fits.
- Every town page links to the services most relevant to that town, and back to service areas.
- Anchors describe the target ("roof leak repair", "how insurance claims work"), never "click here".
- `related:` front matter feeds the sidebar; keep it to 2 to 4 truly related pages.

## 6. Schema

The kit writes one JSON-LD `@graph` per page:
- The site node (`#organization`), typed `Organization`, with `name`, `url`, `logo`, `image`, `telephone`,
  `email`, `areaServed` (main city plus every town as `City` nodes), `description`, optional `sameAs`.
  Not `RoofingContractor`, `Plumber` or any `LocalBusiness` type: the site arranges the work and does not
  do it, and Google's structured data policy forbids misrepresenting ownership, affiliation or primary
  purpose. Nothing is lost: LocalBusiness rich results need an address, which these sites don't publish,
  while Organization markup is what Google reads for the logo and contact details.
- `WebSite` (with `alternateName` set to the domain), `WebPage` (with `dateModified`), `BreadcrumbList`.
- `Service` on home, service and town pages (`serviceType`, `broker` pointing to the organization,
  `areaServed`). schema.org defines `broker` as the party that arranges an exchange between a buyer and a
  seller, which is what the site does; `provider` would say the site does the work.
- `Article` on guides (`datePublished`, `dateModified`, `author` and `publisher` as the organization).

**One name everywhere.** Google picks the site name it shows above each result from the WebSite schema,
the Organization name, `og:site_name`, the title and the header, and asks for one name used consistently.
The build uses `brand` for all of them, and the audit fails if any differ (including the header wordmark).

Never add:
- **FAQPage:** since August 2023 Google shows FAQ rich results only for well-known government and health
  sites. It does nothing here and adds weight. FAQs stay as visible `<details>` content.
- **Review, AggregateRating:** there are no real reviews to mark up. Self-serving review markup is a
  manual-action risk.
- **PostalAddress / geo:** a referral site has no office. A fake address is worse than none.
- **HowTo:** retired from Google's results.

## 7. Technical SEO the kit handles (don't undo it)

- Canonical on every page, absolute HTTPS, no trailing-slash duplicates (`auto-trailing-slash`).
- `www.` and `http://` redirect to the bare HTTPS domain (repo-level redirect Worker and Always Use HTTPS).
- `sitemap.xml` with every indexable page and a per-page `lastmod` that moves only when that page's
  words, links, schema, phone or menus change (not for stylesheet versions, tracking scripts or the
  copyright year); `robots.txt` points to it. The audit fails if a date falls behind a change.
- `noindex, follow` on thank-you and 404; 404 served with a real 404 status.
- Open Graph and Twitter tags with a 1200x630 share image.
- No web fonts (system font stack), one small CSS file, one tiny script, hashed asset URLs cached for a
  year, images with width/height (no layout shift), lazy loading below the fold, `fetchpriority="high"`
  on the hero. This keeps Core Web Vitals green on mobile.
- Security headers in `_headers`.
- Click-to-call `tel:` links with class `wc-phone` for call tracking; the `<!-- HEAD_SCRIPTS -->` marker
  is where the WhatConverts script goes (set `tracking_script` in `site.json`).

## 8. What Google penalizes (and the kit's guard against it)

| Risk | What it looks like | Guard |
| --- | --- | --- |
| Doorway pages | Town pages with swapped names | Real local facts per town; audit's shared-wording check |
| Scaled content abuse | Many thin pages made for search | 5 or 6 services, 5 or 6 towns, depth per page |
| Fake reviews / ratings | Testimonials, star schema | Banned phrases in the audit; no review schema |
| Misleading business info | Fake address, "our crew", a contractor schema type | No address, plain disclosure, Organization schema, audit bans |
| Hidden purpose | Company look with who-does-the-work moved to fine print | One plain sentence in the footer, homepage, About and How It Works |
| Doorway network | Several domains for nearby towns in the same trade, all feeding one offer | One site per trade per service radius; nearby towns become town pages on the existing site |
| Link schemes | Bought links, PBNs, link packages | Don't. Earn local mentions instead |
| Keyword stuffing | Town name in every sentence | Read it aloud; the keyword goes where a person would put it |

## 9. Off-page: links and mentions

Good, slow and real:
- Local chamber of commerce or business association listing (often paid membership with a profile link).
- Sponsoring a youth team, school event or charity run (sponsor pages link out).
- Local news or neighborhood blogs: a useful local resource (a storm-season checklist, a permit guide)
  gets cited.
- Resource pages from local organizations (HOA management companies, realtors' homeowner resources).
- Once a renter is in place: their real directory listings (BBB, Angi, Yelp, Nextdoor) and their GBP
  can reference the site.

Skip: indexing services (OmegaIndexer and the like), link packages, PBNs, comment and forum spam,
directory blasts, expired-domain redirects. They waste money or get the domain penalized, and a
penalized domain can't be rented.

## 10. After launch: indexing and measurement

- **Google Search Console:** add a **Domain** property (covers http, https and www), verify through
  Cloudflare DNS, submit `/sitemap.xml`, and use URL Inspection → Request indexing for the homepage and
  service pages. Ignore "Page with redirect" for the http and www URLs.
- **Bing Webmaster Tools:** import from Search Console (one click), which also feeds DuckDuckGo and Yahoo.
- **Cloudflare Crawler Hints:** turn on (Caching → Configuration). It pings IndexNow (Bing, Yandex and
  others) when pages change. Google doesn't use IndexNow; it uses the sitemap.
- **What to watch:** Search Console Performance (queries, pages, average position), Coverage/Pages for
  "Crawled, currently not indexed" (usually a thin or duplicate page: improve it), and call/form counts
  from WhatConverts.
- **Timeline:** new domains usually take weeks to a few months to settle. Improve the pages that get
  impressions but few clicks (title and description) or rank 8 to 20 (depth and links).
- **Handover:** when a renter takes over, add them to Search Console as a Full user rather than giving
  away ownership.
