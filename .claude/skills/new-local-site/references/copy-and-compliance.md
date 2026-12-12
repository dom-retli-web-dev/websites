# Copy and compliance

The voice the user approved, the exact referral wording, what never to write, and the legal checks.
Most of this came from direct corrections, so treat the wording here as settled.

## Voice

- Plain, short sentences, second person ("your roof"). Concrete nouns and verbs. Read it aloud.
- Calm and useful, like a knowledgeable neighbor. No sales pitch, no urgency tricks.
- No em dashes or en dashes (use a comma, colon, parentheses or a new sentence). No exclamation marks.
- No filler adjectives or stock phrases: premier, top-notch, seamless, unparalleled, world-class,
  cutting-edge, state-of-the-art, hassle-free, one-stop, trusted experts, look no further, second to none.
- The site reads like a local business. "Call us", "Request your free estimate", "We serve Cypress and
  nearby towns", "Contact us" are all fine, because the site really takes the call and the request.
  "We" never does the work: never "we repair", "our crew", "our technicians", "our work", "we install".
- The user twice rejected a hero sentence for sounding off, so keep the hero lead in the proven pattern
  (below) and don't get creative there.

## Looking like a local business, honestly

The user wants each site to look as much like a real local business as possible. Everything that can be
shown truthfully is shown; nothing that would make a visitor believe the site does the work is.

- **Do:** one brand name everywhere (the domain's words), the monogram logo, a working email at the
  domain, the phone on every page, a service area page with an original map, "call us" voice, a photo set
  that looks consistent (same light, same regional houses), clean About and How It Works pages.
- **Don't:** invent reviews, licenses, years, addresses, founders, team members, author profiles or a
  company history; use the same crew, truck or uniform across photos to suggest a staff; use AI-made
  "company" photos; hide who gives the estimates and does the work in fine print.

Why the line sits there: Google's helpful-content guidance says any deception makes a page untrustworthy
to its ranking systems, and the rater guidelines rate a site with a hidden or deceptive purpose Lowest.
The polish has no ranking downside; hiding the referral has a large one.

## Where and how the referral is said

Low-key and plain, following the Livonia site. The user asked twice to tone it down, so it is one
sentence in each of these places and nowhere else (no "referral service" banners on service or town
pages):

1. **Homepage, "Getting your free estimate" section,** after the three steps:
   > Your request goes to an independent local {pro} who covers your part of {region}.
   > [See how it works](/how-your-request-works).
2. **About page, first paragraph:** what the site does ("Call us or send one short request, and an
   independent local {pro} who covers your area follows up, looks at the job and gives you a written
   estimate. If you go ahead, that contractor does the work."). The page ends with "How this site is
   paid": the contractors are independent businesses, and the site may be paid by the contractor or a
   lead network, which never adds a fee for the homeowner.
3. **How It Works page** (`/how-your-request-works`; the URL never changes): the steps, what it costs,
   how the site is paid, what to do if something goes wrong.
4. **Footer brand block, every page** (written by `build.py`):
   > {Brand} connects homeowners with independent local {pros}, who give the estimates and do the work.
5. **The estimate form's consent line** (below) and the **terms and privacy policy.**

Never use: "Get connected", "not the {trade} company itself", "No. We are a referral service",
"we are a referral service" as an opener anywhere, "We do not operate a staffed office", or a FAQ
question about who does the work (the answer lives on About and How It Works).

## Proven fixed wording

- **Hero lead:** "{Two or three symptoms or jobs}? Tell us what is going on, and a local {pro} will
  follow up with a free estimate."
- **Hero points:** Free estimates / No obligation / Serving {City} and nearby towns.
- **Hero eyebrow:** "{Trade} help for {City} homes".
- **CTA band:** "Free estimate, no obligation."
- **Sidebar card:** "Talk to a local {pro_short}. Free estimates in {Town} and nearby towns. Call or send
  a request and a local {pro_short} will follow up."
- **Call lines:** "Call {phone} or send a request and a local {pro} will follow up."

"Free estimate" is a promise on the renter's behalf. LeadSmart contractors normally give them; if a
renter doesn't, change `hero_points` and the CTA band.

## Never write (the audit enforces most of this)

- Reviews, testimonials, star ratings, "5-star", "A+ rated", review counts.
- Licenses, insurance, bonding, certifications or awards claimed for the site or "our" contractors.
  Advice is fine: "Ask for proof of liability insurance."
- Years in business, jobs completed, "family-owned", "satisfaction guaranteed", "#1", "best in {city}".
- Prices, unless sourced (name the source and year in RESEARCH.md). Prefer cost factors.
- An address, a fake office, or photos captioned as "our work" or "a recent job".
- A founder, owner, team member or author profile, a "reviewed by" line, or a company history
  ("started in 2009", "our story"). Google's helpful-content guidance names invented creator profiles.
- Anything that offers to handle, negotiate or "maximize" an insurance claim.
- Placeholder text: TODO, lorem, 555-01xx numbers at launch.

## Facts and sources

Every local fact, law, statistic or date goes in `<domain>/RESEARCH.md` with its URL and the date you
checked it. On the page, name the source where it helps trust ("Harris County's published permit list,
checked December 2026"). Where you can't confirm something, hedge and point to the authority ("check with
the city's building department before work starts"). Recheck everything yearly.

## Legal checks by state (research the actual state every time)

Look up, for the trade and state: who licenses the trade (state board, city, none), contract requirements,
cooling-off rules for home solicitation, insurance-claim rules for contractors, permit authority, and
anything about advertising or lead referral for that trade. Then write only what the site may say.

**Texas (used on cypressroofingtx.com, confirm still current):**
- Insurance Code §4102.163: a contractor may not act as a public adjuster or adjust a claim for a
  property it repairs. So the site never offers claim help beyond documentation and estimates.
- Insurance Code chapter 707: a contractor may not waive, rebate or absorb a deductible. Mention the
  deductible only to say it is the homeowner's to pay and illegal to waive.
- Business and Commerce Code §27.02: roofing contracts of $1,000 or more paid by insurance must carry a
  specific notice.
- No state license for roofing contractors (plumbing, electrical and HVAC are state-licensed; mold
  remediation over a size threshold needs a TDLR license, relevant to water damage).

**States where the business look is off (check every new state):** some states make it a crime for
anyone not licensed or registered to advertise as available to do contractor work. Florida (s. 489.127(1)(f))
and Washington (RCW 18.27.100) are two; check California, New Jersey and the actual state before building.
In those states use the fuller referral wording instead: the footer line becomes "{Brand} is a referral
service. Your request goes to an independent local contractor, who gives you the estimate and does the
work."; the homepage sentence becomes "{Brand} does not do the {trade} work itself. Your request goes to an
independent local {pro} who covers your part of {region}."; and the copy never says "call us" about the
work itself ("call {phone} to reach a local {pro}" instead). A takedown or an attorney general letter ends
the site's rankings, so this wins over looks. Record the statute in `RESEARCH.md`.

**Starting points elsewhere (verify before using):** Florida licenses roofing at the state level and
restricts contractor incentives around roof insurance claims (s. 489.147). New Jersey requires home
improvement contractor registration. Washington requires contractor registration with L&I. Michigan
licenses residential builders and maintenance and alteration contractors. Ohio licenses plumbing,
electrical and HVAC at the state level, while roofing and general work are local. Georgia licenses
residential and general contractors above a job-size threshold.

## Federal and platform rules behind the bans

- **FTC rule on consumer reviews and testimonials (16 CFR Part 465, in force since October 2024):** fake
  or AI-invented reviews and testimonials carry civil penalties per violation.
- **FTC Act section 5:** don't imply the site is the contractor, or claim qualifications it doesn't have.
- **Consent for calls and texts:** the estimate form's fine print ("an independent local {pro} may
  call, text or email you about your request. Consent is not a condition of buying anything.") is
  written by `build.py`. Keep it.
- **Google spam policies:** doorway pages, scaled content abuse, fake reviews and misleading business
  information all lead to demotion or removal.

## Photos and captions

Captions describe what is in the photo ("Shingles and a ridge vent on a pitched roof"), never who did
it. Alt text describes the image for someone who can't see it. See `images.md`.
