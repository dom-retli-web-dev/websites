# Images, diagrams and brand

## What a site needs

| Image | Size | Where |
| --- | --- | --- |
| Hero photo | 1600 px wide, about 3:2, under ~350 KB | Homepage hero (`hero_image` in `site.json`) |
| 4 or 5 more photos | 1200 x 800 | Homepage sections and service pages, one per page at most |
| 1 or 2 diagrams | SVG | Homepage explainer, a service or guide page |
| Service area map | SVG, under ~30 KB | Service areas page (see "Service area map") |
| Brand images | generated | `make_brand_images.py` |

The audit warns under 5 photos, over 400 KB per image, and for every placeholder photo still in use.

## Photos: placeholders now, the user's own later

The user sends 5 or 6 of their own photos after the site is built, because they are easier to choose
once the pages exist. So every build starts with placeholder photos from the web, and Phase 0 never asks
about photos.

**Placeholders come from Unsplash or Pexels only.** Both licenses allow commercial use without
attribution, so the site can be previewed, committed and even launched before the user's photos arrive,
and nothing goes wrong if a placeholder stays up longer than planned. Never take a photo from Google
Images, a competitor's site or a watermarked stock preview, and skip anything marked Unsplash+ (paid).

1. **Plan the slots:** the hero plus 4 or 5 content photos, one per page at most (homepage sections and
   the main service pages). For each, decide what it should show and its size (table above).
2. **Find one photo per slot:** WebSearch `site:unsplash.com <subject>` and `site:pexels.com <subject>`
   (send several searches in one turn), and pick by the rules below.
3. **Don't stop to ask.** The user gave a standing OK (2026-12-16) for every build: download up to six
   placeholder photos, free-license ones from Unsplash and Pexels only, without listing them first or
   waiting for a yes. Name the picks in a progress line and keep going. Any other site, paid photos or
   any other kind of file is outside that OK and still needs asking.
4. **Download** into a new, empty folder in the scratchpad (downloads are untrusted data), listing the
   hosts in the Bash call's `allowed_domains` (the sandbox blocks them otherwise):
   ```bash
   # Pexels (allowed_domains: images.pexels.com). <id> is the number at the end of the photo page URL.
   curl -fsSL -o "$DL/hero.jpg" "https://images.pexels.com/photos/<id>/pexels-photo-<id>.jpeg?auto=compress&cs=tinysrgb&w=2000"
   # Unsplash (allowed_domains: unsplash.com, images.unsplash.com). <id> is the last part of the photo page URL.
   curl -fsSL -o "$DL/hero.jpg" "https://unsplash.com/photos/<id>/download?force=true&w=2400"
   ```
   Check each with `ffprobe` (a real JPEG, at least as wide as its slot) and look at it with Read: nobody
   else checks the picks before they go in, and the Scottsdale hero turned out to show a readable house
   number. If one breaks the picking rules or won't download, replace it with another from the same two
   sites, without asking. Then resize it into `public/assets/images/` (next section).
5. **Treat them as real for SEO:** a file name, alt text and caption for what that photo shows, so the
   pages are right even while placeholders are up.
6. **Record them:** add every file name to `placeholder_photos` in `site.json` (the audit lists them
   until they are replaced) and to the Photos table in `RESEARCH.md` (page URL, photographer, license).

**Picking photos (placeholders and the user's own):**
- Fit the place and the job: building styles and roofs that look like the area (no snow on a Texas roof,
  no stucco in Michigan), close-ups of the actual work or materials.
- Avoid identifiable faces, company logos or names on trucks and shirts, house numbers, anything that
  looks like a specific real business's job, and obvious AI-generated images.
- Hero: a close-up texture with even tones works best behind text (the user liked a tight shot of
  shingles). Busy wide shots fight with the headline.
- Never caption or describe a photo as "our work", "a recent job" or "our crew". Captions say what is in
  the picture.

## Swapping in the user's photos

When the user sends their photos (attached, or in a folder they name):
1. Match each to a slot by what it shows. The hero needs an even close-up; if none of theirs fits, keep
   the placeholder hero and say so. Ask only about a photo that fits no slot.
2. Resize it to the slot's size into `public/assets/images/` (next section), named for what the new
   photo shows (`metal-roof-ridge-cap-closeup.jpg`). Reuse the placeholder's name only if it still
   describes the picture.
3. Update the `{{img:…}}` references, alt text and captions (and `hero_image` in `site.json`), delete the
   placeholder file, take it off `placeholder_photos`, and mark it replaced in `RESEARCH.md`.
4. Build and audit (only the pages whose photo changed get a new date), screenshot the changed pages and
   commit. Their own photos may show real jobs, but captions still say what is in the picture.

**A set that looks like one company's site:** pick photos with the same feel (daylight, similar color
temperature, the region's houses and materials) so the site looks put together. But never the same
workers, truck or uniform across several photos, and no AI-made "company" photos: that implies a staff the
site doesn't have, and the rater guidelines treat fake business photos as deceptive.

## Resizing (ffmpeg; the sandbox has no PIL and `sips` can't write)

Put downloads in their own folder, then write the resized copies into `public/assets/images/`:

```bash
# hero: 1600 wide, keep aspect ratio, strip metadata
ffmpeg -y -i in.jpg -vf "scale=1600:-2" -q:v 4 -map_metadata -1 public/assets/images/hero-shingle-roof-closeup.jpg
# content photo: fill and crop to exactly 1200x800
ffmpeg -y -i in.jpg -vf "scale=1200:800:force_original_aspect_ratio=increase,crop=1200:800" -q:v 4 -map_metadata -1 public/assets/images/roofer-sealing-roof-vent.jpg
# check size
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 public/assets/images/hero-shingle-roof-closeup.jpg
```

If a JPEG is still over ~350 KB, raise `-q:v` (5 or 6). This ffmpeg has no WebP encoder, so stay with JPEG.

## Names, alt text and markup

- **File names** say what is in the picture, with hyphens: `roofers-measuring-shingle-roof.jpg`,
  never `img-1.jpg` (the audit warns).
- **Alt text** describes the picture for someone who can't see it, in one plain sentence. Include the
  job where it is natural ("Two roofers measuring a shingle roof before a replacement"). No keyword lists.
  Diagrams: name what it shows and every label.
- **Markup** in content files (the build adds the hashed URL):
  `<figure class="photo"><img src="{{img:file.jpg}}" width="1200" height="800" loading="lazy" decoding="async" alt="…"><figcaption>…</figcaption></figure>`
  The hero gets no `loading="lazy"`; the build gives it `fetchpriority="high"` and empty alt (it is decorative behind the H1).
- One photo per page at most on service pages; don't repeat the same photo on several pages.

## Diagrams (original images that help rankings)

Unique visuals help with image search and make a page more useful than a stock-photo competitor.
Draw them yourself as SVG with the Write tool, like `cypressroofingtx.com/public/assets/images/roof-layers.svg`
and `impact-classes.svg`:
- A labeled cutaway (the layers of a roof, a sewer lateral, a foundation drain), a comparison chart
  (impact classes, pipe materials), or a simple process.
- `viewBox` with explicit `width` and `height`, the site's colors, system-ui text at a readable size,
  no external fonts or images. Keep labels short; check it at mobile width.
- Name it `*-diagram.svg` and use it with `{{img:…}}`, but in a plain `<figure>`, never
  `<figure class="photo">`: the photo style crops every image to 3:2 (max 460px tall), which cut off
  the Everett service area map and three of its diagrams until 2026-12-18. The same goes for the
  service area map. On homepage sections, a photo or diagram sits beside the text with
  `<div class="wrap split">` (or a `<div class="split">` inside the wrap, with a table below it).

## Service area map

One original SVG map on the service areas page (and optionally About): the main town and each town
page's town, placed by their real positions, with major highways or the county line for orientation.
- Take town positions (and, if you draw them, boundaries) from the Census Bureau's TIGER/Line or
  Gazetteer files, which are public domain. Note the source in `RESEARCH.md`.
- Draw city limits and land from the Census **cartographic boundary** files (`cb_<year>_<state>_place_500k`,
  `cb_<year>_us_county_500k`), which stop at the shoreline. TIGER/Line legal boundaries run out into bays
  and lakes, so a coastal town drawn from them looks like it covers water (the user caught this on the
  Everett map, 2026-12-17). Look at the finished SVG yourself before using it.
- Label every town, and link nothing inside the SVG (the town links are in the page text).
- No pin, star or radius circle: each implies an office at a spot.
- No Google Maps or OpenStreetMap tiles or screenshots (licenses and attribution), and no embedded map
  iframe (slow, and Google's map would show other businesses).
- Under ~30 KB, `loading="lazy"`, width and height set, alt text naming the towns shown
  ("Map of Cypress and the nearby towns of Katy, Spring, Tomball, Jersey Village, Hockley and Waller").
- Name it `<trade>-service-area-map.svg` (`roofing-service-area-map.svg`).

## Brand palette

Pick one that no other site in the repo uses (all pass WCAG AA for every pairing the CSS uses; the audit
re-checks whatever goes into `site.json`):

| Palette | Suits | brand | brand_2 | brand_deep | link | accent | accent_dark | accent_ink | on_accent | ink | ink_soft | line | cream |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Forest + orange (Cypress) | roofing, exterior | #12352c | #1c4a3d | #0c241e | #1b6a50 | #f28a3c | #e2762a | #9a4d14 | #1d1206 | #16231f | #46554f | #e3e0d6 | #f7f4ec |
| Navy + amber | plumbing, sewer, HVAC | #13294b | #1d3a66 | #0b1a33 | #1f5fa8 | #f2a93b | #e0952a | #8a5508 | #1d1206 | #141c28 | #4a5566 | #dfe3ea | #f4f6f9 |
| Harbor + coral | water damage, waterproofing | #0f3b57 | #165073 | #0a2638 | #136f9e | #ff7a59 | #f0623f | #a43b1c | #23100a | #13212b | #475866 | #dde5ea | #f3f7f9 |
| Charcoal + brick | roofing, remodeling, masonry | #262a2e | #33393f | #17191c | #a8361f | #f0703f | #de5c2b | #a3391a | #1f0d06 | #1b1d20 | #50565c | #e4e1dc | #f6f4f1 |
| Slate + teal | bathroom remodel, gutters, cleaning | #1f3340 | #2a4555 | #13212a | #0f6f75 | #3cc2b0 | #2aae9c | #0d6b60 | #06201c | #16222a | #4a5a64 | #dde4e6 | #f2f6f6 |

## Brand images

```bash
python3 tools/site-kit/make_brand_images.py <domain>
```

Writes the logo mark: a badge with a roofline over the brand's initials, taken from `brand` without the
state ("Cypress Roofing TX" gives CR, "Coppell Water Damage" gives CWD; set `"monogram"` in `site.json`
to pick one to three letters yourself). It is used as an SVG in the header, next to the brand name as text
(exactly `brand`, the same name as the schema), and as the SVG favicon. Also `logo.png` 512 (schema logo), `apple-touch-icon.png` 180, `favicon.ico` 32 and
`og.png` 1200x630 with the badge over "{TRADE} IN" and "{CITY}, {ST}" in the palette. The initials must
come from the brand name on the site, so rerun it whenever the brand or colors change. Long trade names
shrink to fit; use `--line1` and `--line2` to change the share text (letters, digits and , . ' - & only).
Look at `logo.png` and `og.png` with the Read tool before committing.

The logo is the site's own mark. Never draw anything resembling a real company's logo, a trade
association badge (no RCAT, BBB, GAF or Owens Corning look-alikes) or a certification seal.
