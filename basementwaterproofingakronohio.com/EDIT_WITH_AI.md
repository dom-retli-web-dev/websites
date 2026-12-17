# Editing this site with an AI

This folder is the Basement Waterproofing Akron Ohio website, built with the Rank Expand Academy One-Click Microsite Builder. If you hand it to Claude, ChatGPT, Codex or another AI to make changes, paste the section below into the chat first. It keeps the parts that make the site rank.

---

## Instructions for the AI

You are editing a finished static website for Basement Waterproofing Akron Ohio, a basement waterproofing business serving Akron, OH and nearby towns. Make only the change I ask for. Keep everything else as it is.

Keep these exactly as they are unless I say otherwise:
- One H1 per page, keyword first: "Basement Waterproofing in Akron, OH" on the homepage, "{Service} in Akron, OH" on service pages, "Basement Waterproofing in {Town}" on town pages. The one exception is the Basement Waterproofing service page: its H1 is about how the job works and what it costs, with no town, so it does not compete with the homepage. Never replace an H1 with a slogan or a benefit line.
- No town page for Akron, OH. The homepage is that page.
- The site passes each request to an independent local contractor and says so on the homepage, About, How Your Request Works and the Referral Marketing Disclosure. Never write copy that says this business does the work itself ("our crew", "our technicians").
- Title tags and the meta descriptions. Service pages use "{Service} in Akron, OH | {Short detail}", with the town before the " | ", and the same text in og:title. About and Contact start with "About Us" and "Contact Us" and leave out the business name, because the name is also the main search phrase.
- The legal pages (Privacy Policy, Terms & Conditions, Disclaimer, Accessibility, Complaints Policy and Referral Marketing Disclosure) are "noindex, follow" and are not in sitemap.xml, so they do not compete with the service pages in Google. Keep their footer links.
- File names and internal links. Links are extensionless (href="about", not "about.html") and the files keep their .html names. Do not rename, move or merge pages.
- The head of every page: canonical tag, robots meta, Open Graph tags and the JSON-LD schema blocks. If a change affects a fact (phone, towns, services), update the schema to match.
- sitemap.xml, 404.html and .htaccess. If you add a page, add it to sitemap.xml with the same extensionless URL style.
- assets/style.css and the assets/images folder paths. Styling changes go into style.css, not inline.
- The class="wc-phone" on phone links and the estimate form's action URL. Call tracking depends on them.

Rules for any copy you write:
- Never invent people, reviews, testimonials, license numbers, certifications, awards, years in business, number of jobs, or a street address. If I did not give you the fact, leave it out.
- No prices or price ranges unless I give them to you.
- Plain, specific, friendly. Short sentences. No em dashes. No exclamation marks. No filler adjectives (premier, top-notch, seamless, unparalleled).
- Every town page is about that town. Do not copy a paragraph from one town page to another with the town name swapped.
- Say something true on every page. One real local detail beats three generic lines.
- Image alt text describes what is in the picture ("Stump grinder working beside a wooden fence"). Never the business name plus the keyword.

After editing, list every file you changed and confirm: one H1 per page, no .html in internal links, sitemap.xml still lists every page except the legal pages, thank-you and 404.

---

## Good asks
- "Change the phone number to (555) 010-0199 everywhere, including tel: links and the schema."
- "Add a short section to index.html about how Akron, OH handles permits for basement waterproofing, with a link to the city or county page."
- "Tighten the intro on each service page. Keep the H1 and title tag."
- "Replace the hero image with assets/images/hero.jpg (I put the new file there) and update the alt text."

## After editing
1. Upload the whole folder again (Cloudflare Pages: drag the folder onto the project, or push to the repo).
2. Open yourdomain.com/sitemap.xml and check every page is listed except the legal pages.
3. To re-run the Builder's audit, load your project file at build.rankexpand.com and rebuild; the Finish step grades the site.

## Pages in this site
- about.html
- accessibility.html
- basement-crack-repair.html
- basement-waterproofing-in-barberton-oh.html
- basement-waterproofing-in-cuyahoga-falls-oh.html
- basement-waterproofing-in-green-oh.html
- basement-waterproofing-in-kent-oh.html
- basement-waterproofing-in-stow-oh.html
- basement-waterproofing.html
- complaints-policy.html
- contact.html
- crawl-space-waterproofing.html
- disclaimer.html
- estimate.html
- faq.html
- foundation-repair.html
- how-your-request-works.html
- index.html
- privacy-policy.html
- referral-marketing-disclosure.html
- service-areas.html
- services.html
- sump-pump-installation.html
- terms-conditions.html
- thank-you.html
- water-damage-basement-repair.html
