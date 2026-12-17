# Launch and handover

## Before the first push

- [ ] `python3 tools/site-kit/audit.py <domain>` says PASS, and you have read every warning.
- [ ] Screenshots checked at desktop and mobile (homepage, one service page, one town page).
- [ ] Every photo is either the user's own or an Unsplash or Pexels placeholder listed in `RESEARCH.md`
      and in `placeholder_photos`. Launching on placeholders is fine; the user swaps them in later.
- [ ] `form_endpoint` is set in `site.json`. Without it the build writes no `wrangler.jsonc` and the
      deploy workflow skips the folder. (The user creates a new form at formspree.io for each site and
      sends the `https://formspree.io/f/…` address.)
- [ ] The domain is added to the user's Cloudflare account with its nameservers pointed there
      (Cloudflare Registrar domains already are). The workflow can't attach a domain Cloudflare doesn't hold.
- [ ] Phone: real number, or the user has chosen to launch on the placeholder so indexing starts sooner
      (Cypress did; the form still captures leads). Swap it the day LeadSmart gives a number.
- [ ] README sites table has the new row; `EDIT_WITH_AI.md` keyword map is filled in.
- [ ] Commit on `main`, then give the user the push command:
      `cd ~/github-projects/websites && git pull --rebase --autostash && git push`

## Right after the push (the user does these; tell them where to click)

1. **GitHub → Actions → Deploy sites:** the run for the new folder should be green. The first deploy
   creates the Worker, attaches the domain and `www.` redirect, and its **Zone settings** job turns on
   Always Use HTTPS and adds the SPF and DMARC records (README, "Zone settings").
2. **Open the site** on a phone: homepage loads on the bare domain, `www.` redirects, the call button
   dials, and a test form submission arrives (Formspree asks to confirm the email on the first one).
3. **Google Search Console:** Add property → **Domain** (not URL prefix) → verify through Cloudflare when
   offered → Sitemaps → submit `https://<domain>/sitemap.xml`. Google finds the pages from there. Optional,
   to ask it to look sooner: URL Inspection → Request indexing for the homepage and each service page.
   Ignore "Page with redirect" for the http and www versions and "Excluded by 'noindex' tag" for the legal
   pages, which are hidden on purpose.
4. **Bing Webmaster Tools:** sign in → Import from Google Search Console. Covers Bing, DuckDuckGo, Yahoo.
5. **Cloudflare → the domain → Caching → Configuration → Crawler Hints: on.** Sends IndexNow pings when
   pages change. Cloudflare refuses this change from an API token, so the deploy can't do it.
6. **Cloudflare → the domain → Email → Email Routing → Get started:** add `contact@<domain>` (or the
   `email` set in `site.json`) forwarding to the user's inbox, and confirm the destination address once.
   Every page shows that address and the schema lists it, so it has to work: a real business answers its
   email, and a bounce tells a visitor the opposite. Send a test message from a phone to check. The SPF
   record the deploy added is Email Routing's own, so the setup finds it in place.
7. **Do not** buy indexing services, link packages or directory blasts (see `seo-playbook.md` section 9).

## When LeadSmart and WhatConverts are set up

- Real phone: set `phone` in `site.json` in the format the site already uses (e.g. `346-567-0106`),
  build, audit, commit, push. Every `tel:` link, the schema telephone and the visible numbers update together.
- WhatConverts: set `tracking_script` in `site.json` to the script `src` the user gives you. The build
  puts it after the `<!-- HEAD_SCRIPTS -->` marker. The random-letter script domain is WhatConverts, not
  an ad network. The `wc-phone` class on every phone link is already there for number swapping.

## First three months

- Weekly at first: Search Console → Pages (anything "Crawled, currently not indexed" is usually thin or
  too similar to another page: improve it) and Performance (queries and positions).
- Pages with impressions but few clicks: rewrite the title and description.
- Pages sitting at positions 8 to 20: add depth (a missing section competitors have, a local fact,
  a diagram) and an internal link or two from stronger pages.
- Earn a few real local links (chamber of commerce, a sponsorship, a useful local resource).

## Renting it out

- Forms: point the Formspree form's notification email at the renter, or forward leads.
- Phone: the WhatConverts number forwards to the renter's line.
- Search Console: add the renter as a **Full** user. Keep ownership.
- Google Business Profile: only the renter can have one, at their own verified address. The site can
  then be their GBP website link.
- If the renter wants their business named on the site, that changes the referral wording; ask the user
  before rewriting. Once a renter is named, states such as Florida, Washington and California require
  their license or registration number in the advertising, so add it in the same change.
- Never add the renter's reviews to the site as schema; real reviews can be quoted only with permission
  and accurate attribution.

## Yearly

Recheck every fact in `RESEARCH.md` (laws, permit rules, statistics), update pages where something
changed, rebuild (the sitemap dates of the changed pages move to that day), commit, and rerun the audit.
