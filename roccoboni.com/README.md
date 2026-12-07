# roccoboni.com

Author site for Rocco Boni. One page: the new book, the earlier book with its endorsements, and a
contact form. Static files in `public/`; `src/worker.js` only handles the contact form.

## How the contact form reaches Rocco

The form posts to `/api/contact`. The Worker emails the message to Rocco's inbox through
Cloudflare Email Routing, from `website@roccoboni.com`, with Reply-To set to the visitor, so he can
answer with Reply. His address is the `CONTACT_TO` Worker secret, not in this repo, because the
repo is public. Bots that fill in the hidden `company` field are told it worked and nothing is sent.

## Before launch, once

1. **Domain:** add `roccoboni.com` to Cloudflare and point its nameservers at Cloudflare at Namecheap
   (it is on Namecheap's default nameservers now). Cloudflare's scan copies Namecheap's defaults:
   delete all of them. The parking `A` record on `roccoboni.com` and the `www` CNAME to
   `parkingpage.namecheap.com` would block the deploy from attaching the domain and the www redirect.
   The `eforward*.registrar-servers.com` MX records and their SPF `TXT` record are Namecheap's email
   forwarding, which Email Routing replaces.
2. **Email Routing:** Cloudflare → `roccoboni.com` → **Email** → **Email Routing** → enable it and
   accept the DNS records it adds. Then **Destination addresses** → add Rocco's Gmail address.
   Cloudflare emails him a link: he has to click it before any message can reach him.
3. **Deploy:** push to `main`. The workflow creates the `rocco-boni` Worker and attaches the domain.
4. **Secret:** Workers & Pages → `rocco-boni` → **Settings** → **Variables and Secrets** → **Add** →
   type **Secret**, name `CONTACT_TO`, value Rocco's Gmail address. (Or, from this folder:
   `npx wrangler secret put CONTACT_TO`.) Deploys keep it.
5. **Test:** send a message from the live site and check it arrives, and that Reply goes to the sender.

Then the usual once-per-domain checklist in the main README (Search Console, sitemap at
`https://roccoboni.com/sitemap.xml`). Skip its DMARC "not sending email" step: this site sends.

## Still to fill in

- **Photo:** save it square, about 640×640, as `public/assets/images/rocco-boni.jpg`, and swap the
  `portrait--placeholder` div in `index.html` for the `<img>` in the comment above it. Add
  `"image": "https://roccoboni.com/assets/images/rocco-boni.jpg"` to the Person in the JSON-LD.
- **Amazon link for The Austerity of the Divine Order:** the page links to an Amazon search for its
  ISBN (`https://www.amazon.com/s?k=9798256900007`) until we have the product URL. Replace it in both
  places in `index.html` (cover link and button), and add the URL to that Book's `sameAs` in the JSON-LD.

## Text sources

- New book description: the publisher's (Wipf and Stock) description, which is also Amazon's.
- Robert John Russell endorsement: the publisher's "Praise for this book" ("Berkley" corrected to Berkeley).
- Tom V. Morris endorsement: as Rocco sent it, from his Amazon review, split into paragraphs.

## Local preview

`python3 .claude/serve-static.py roccoboni.com/public 8792` from the repo root. The form can't send
from there (no Worker), so it shows its error message.
