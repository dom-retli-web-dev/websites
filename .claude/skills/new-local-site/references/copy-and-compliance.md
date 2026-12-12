# Copy and compliance

The voice the user approved, the exact referral wording, what never to write, and the legal checks.
Most of this came from direct corrections, so treat the wording here as settled.

## Voice

- Plain, short sentences, second person ("your roof"). Concrete nouns and verbs. Read it aloud.
- Calm and useful, like a knowledgeable neighbor. No sales pitch, no urgency tricks.
- No em dashes or en dashes (use a comma, colon, parentheses or a new sentence). No exclamation marks.
- No filler adjectives or stock phrases: premier, top-notch, seamless, unparalleled, world-class,
  cutting-edge, state-of-the-art, hassle-free, one-stop, trusted experts, look no further, second to none.
- "We" means the referral service and only what it does: "We accept roofing requests from all over
  Cypress", "we pass your request to…". Never "we repair", "our crew", "our technicians", "our work".
- The user twice rejected a hero sentence for sounding off, so keep the hero lead in the proven pattern
  (below) and don't get creative there.

## Where and how the referral is mentioned

Low-key, following the Livonia site. The user asked twice to tone it down. It appears in these places
and nowhere else:

1. **Homepage, "How your request works" section** (after the three steps), exactly this shape:
   > {Brand} does not do the {trade} work itself. When you call or send the form, we pass your request
   > to an independent local {pro} who covers your part of {region}. That contractor contacts you,
   > gives you the estimate and does the work.
2. **About page:** "We are a referral service. We are not a {trade} company, we do not have crews…
   The contractor who contacts you is an independent business… We may be paid for the referral."
3. **How Your Request Works page:** the full process and the payment disclosure.
4. **Footer, every page** (written by `build.py`):
   > {Brand} is a referral service. Your request goes to an independent local contractor, who…
   > This is a service-area business. We do not operate a staffed office in {City}, {ST}.
5. **Terms and privacy policy.**

Never use: "Get connected", "not the {trade} company itself", "No. We are a referral service",
"we are a referral service" as an opener on a service or town page, or a homepage FAQ about who does
the work (the user had it removed). On the FAQ page the question is "Who gives the estimate and does the
work?" with a soft two-sentence answer.

## Proven fixed wording

- **Hero lead:** "{Two or three symptoms or jobs}? Tell us what is going on, and a local {pro} will
  follow up with a free estimate."
- **Hero points:** Free estimates / No obligation / Serving {City} and nearby towns.
- **Hero eyebrow:** "{Trade} help for {City} homes".
- **CTA band:** "Free estimate, no obligation."
- **Sidebar card:** "Talk to a local {pro_short}. Describe the problem once. A contractor who covers
  your ZIP follows up."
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
