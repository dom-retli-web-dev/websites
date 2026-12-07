# websites

One folder per website. Each folder is its own Cloudflare Worker. A push to `main`
deploys only the sites whose folders changed, via GitHub Actions
(`.github/workflows/deploy.yml`).

| Folder | Worker name | Type |
| --- | --- | --- |
| `thedelightedbaker.com/` | `the-delighted-baker` | Astro (server rendering, KV storage) |
| `basementwaterproofingakronohio.com/` | `basement-waterproofing-akron-ohio` | Plain static files in `public/` |
| `sewerlinerepairlivonia.com/` | `sewer-line-repair-livonia` | Plain static files in `public/` |
| `roccoboni.com/` | `rocco-boni` | Static files in `public/`, plus a Worker for the contact form |

## How deploys work

- Any top-level folder with a `wrangler.jsonc` is a site. Nothing else to register.
- On a push to `main`, the workflow diffs the push and deploys each changed site in its own job.
- If the folder has a `package.json`, it installs dependencies (pnpm or npm, from the lockfile)
  and runs `build` if there is one. Otherwise the files are uploaded as they are.
- `wrangler deploy` creates the Worker on its first deploy and attaches any custom domain
  listed under `routes` in `wrangler.jsonc`, including the DNS record.
- Redeploy by hand: GitHub → **Actions** → **Deploy sites** → **Run workflow**, then enter a
  folder name or `all`.

Do not also connect these Workers to Git in the Cloudflare dashboard (Workers Builds), or every
push deploys twice.

## One-time setup

1. **Cloudflare API token:** dashboard → profile icon → **My Profile** → **API Tokens** →
   **Create Token** → template **Edit Cloudflare Workers**. Add two permissions to it:
   **Zone → Zone → Read** and **Zone → Zone Settings → Edit** (for Always Use HTTPS, see below).
   Account resources: your account. Zone resources: **All zones** (so new domains work without
   editing the token).
2. **Cloudflare account ID:** dashboard → **Workers & Pages** → shown in the right sidebar
   (or in the dashboard URL after `dash.cloudflare.com/`).
3. **GitHub environment:** repo → **Settings** → **Environments** → **New environment** →
   name it `production`.
   - **Deployment branches and tags:** choose **Selected branches and tags** → add `main`.
   - **Environment secrets:** add `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

The token only exists in that GitHub environment. It is never in a file in this repo, and only
workflow runs on `main` can read it.

## Adding a new site

1. Add the domain to your Cloudflare account (**Add a domain**) and point its nameservers at
   Cloudflare at the registrar. Domains bought through Cloudflare Registrar skip this.
2. Create a sibling folder named after the domain, e.g. `example.com/`.
3. Static site: put the files in `example.com/public/`, copy
   `basementwaterproofingakronohio.com/wrangler.jsonc`, and change `name` and the `routes` pattern.
4. Push to `main`. The workflow creates the Worker and attaches the domain, attaches
   `www.` + the domain to the shared redirect Worker, and turns on Always Use HTTPS (see below).
   Don't add a `www` DNS record or redirect rule in the dashboard: an existing `www` record blocks
   the attach.

Once the site is live, once per domain:

- [ ] **Google Search Console:** add the site as a **Domain** property, not a URL-prefix one, so it
      covers `http`, `https` and `www` together. Verify it through Cloudflare when offered. Submit
      `https://example.com/sitemap.xml`.
- [ ] **Ignore "Page with redirect"** in Search Console for the `http://` and `www.` URLs. Those
      redirect to the real pages on purpose and are never indexed themselves.
- [ ] **Optional, Cloudflare → Email → DMARC Management:** mark the domain as not sending email.
      It adds SPF and DMARC records so mail servers reject anyone faking mail from the domain.
      Not for `roccoboni.com`: its contact form sends email from the domain.

## www redirects

`tools/www-redirect/` is one Worker, `www-redirects`, that answers `www.` for every site and
301-redirects it to the bare domain, keeping the path and query (`www.example.com/faq` →
`https://example.com/faq`). Its domain list is not kept anywhere: on each deploy
`make_config.py` reads every custom domain under `routes` in the sites' `wrangler.jsonc` files
and adds `www.` in front. The workflow redeploys it when a site's `wrangler.jsonc` changes, when
the Worker changes, and on every manual run. The baker's domain was attached in the dashboard, so
its `wrangler.jsonc` has no `routes`; it is listed in `DASHBOARD_DOMAINS` in `make_config.py`
instead.

To see which names it would attach: `python3 tools/www-redirect/make_config.py`.

## Always Use HTTPS

The same domains get Cloudflare's **Always Use HTTPS** zone setting, which 301-redirects `http://`
to `https://`. The workflow's **Turn on Always Use HTTPS** job runs
`tools/www-redirect/always_https.py` whenever the www redirects are redeployed. It only changes
zones where the setting is off. If the job fails with HTTP 403, the API token is missing the two
Zone permissions in **One-time setup**.

## Deploying from your own computer

Needs Node and a one-time `npx wrangler login` (browser sign-in, no token needed).

```bash
cd thedelightedbaker.com && pnpm install && pnpm run deploy
```

```bash
cd basementwaterproofingakronohio.com && npx wrangler deploy
```

## Notes

- `thedelightedbaker.com`'s domain was attached in the dashboard before this pipeline existed, so
  its `wrangler.jsonc` has no `routes`. Deploys leave that domain as it is.
- The baker's `BREAD_LIST_TOKEN` secret and `BREAD_LIST` KV data live in Cloudflare; deploys don't
  touch them.
- `basementwaterproofingakronohio.com/EDIT_WITH_AI.md` holds the editing rules for that site. Give
  it to any AI tool before editing. It sits outside `public/`, so it is never published.
- `basementwaterproofingakronohio.com/public/.htaccess` is only for Apache hosting. `.assetsignore`
  keeps it off Cloudflare; `html_handling` in `wrangler.jsonc` does the same job.
- Forms on the basement site post to Formspree, so that site needs no server code.
- `roccoboni.com`'s contact form is sent by its own Worker through Cloudflare Email Routing, to the
  address in its `CONTACT_TO` secret. Setup steps are in `roccoboni.com/README.md`.
