# site-kit

Everything needed to build a new local lead-gen site like `cypressroofingtx.com`. The step-by-step
process, the SEO rules and the copy rules are in the Claude Code skill at
`.claude/skills/new-local-site/` (ask Claude to "build a new site for <job> in <town>").

| File | What it does |
| --- | --- |
| `new_site.py <domain>` | Copies `template/` to `<domain>/` and writes `EDIT_WITH_AI.md` and `RESEARCH.md`. |
| `new_site.py <domain> --stubs` | Creates a page from `skeletons/` for each service, town and guide in `site.json`. Never overwrites. |
| `make_brand_images.py <domain>` | Draws the logo mark, favicon, touch icon, `logo.png` and the share image from `site.json`. |
| `audit.py <domain>` | SEO, copy and compliance checks on the built `public/` folder. Exit 1 on errors. |
| `template/` | `build.py`, `site.json`, shared pages, CSS and JS for a new site. |
| `skeletons/` | Service, town and guide page outlines with word targets. |

Standard library Python only (3.9+). No installs.

```bash
python3 tools/site-kit/new_site.py example.com
# fill in example.com/site.json
python3 tools/site-kit/new_site.py example.com --stubs
python3 tools/site-kit/make_brand_images.py example.com
python3 example.com/build.py && python3 tools/site-kit/audit.py example.com
```

The audit also works on older sites (`python3 tools/site-kit/audit.py cypressroofingtx.com`).

For a real contractor's own site (not a referral site), set `"business_type": "owner"` in `site.json`, as
`joethermheatingandcooling.com` does. The audit then drops the referral checks (How It Works page, footer wording,
`Organization` schema), asks for `license_number`, and leaves the text inside `<blockquote class="review">` alone,
because real reviews stay word for word. `"city_is_region": true` is for a site whose main place is a region, such as
Southeast Michigan. The template itself is still written for referral sites, so start from the Joe Therm folder.
Improvements to `template/build.py` don't reach sites already built; copy it over by hand if you want
them there, then build and audit.
