# websites

One folder per website. Each folder is its own Cloudflare Worker, and Cloudflare
redeploys a site automatically when a push to `main` changes files in that folder.

| Folder | Worker name | Type | Build command | Deploy command |
| --- | --- | --- | --- | --- |
| `thedelightedbaker.com/` | `the-delighted-baker` | Astro (server rendering, KV storage) | `pnpm run build` | `npx wrangler deploy` |
| `basementwaterproofingakronohio.com/` | `basement-waterproofing-akron-ohio` | Plain static files in `public/` | *(none)* | `npx wrangler deploy` |

The Worker name in each site's `wrangler.jsonc` must match the Worker name in Cloudflare.

## How auto-deploy works

Each Worker is connected to this repo with **Cloudflare Workers Builds** (the dashboard's
Git integration). Each connection has its own root directory and build watch path, so a
push that only touches one site's folder only rebuilds that site. No GitHub Actions and
no Cloudflare API key stored in GitHub.

### Connect an existing Worker (thedelightedbaker.com)

1. Cloudflare dashboard → **Workers & Pages** → `the-delighted-baker` → **Settings** → **Build** → **Connect**.
2. Pick the GitHub account and this repository (install the Cloudflare GitHub app if asked).
3. Settings:
   - **Branch:** `main`
   - **Build command:** `pnpm run build`
   - **Deploy command:** `npx wrangler deploy`
   - **Root directory (path):** `thedelightedbaker.com`
   - **Build watch paths → Include:** `thedelightedbaker.com/*`
   - **Non-production branch builds:** off
4. Save. Push a change to `thedelightedbaker.com/` on `main` to test it.

The `BREAD_LIST_TOKEN` secret and the `BREAD_LIST` KV data stay in Cloudflare; builds don't touch them.

### Create a new Worker from the repo (basementwaterproofingakronohio.com)

1. **Workers & Pages** → **Create** → **Import a repository** → pick this repository.
2. **Project name:** `basement-waterproofing-akron-ohio`
3. Settings:
   - **Build command:** leave empty
   - **Deploy command:** `npx wrangler deploy`
   - **Root directory (path):** `basementwaterproofingakronohio.com`
   - **Build watch paths → Include:** `basementwaterproofingakronohio.com/*`
4. After the first deploy: Worker → **Settings** → **Domains & Routes** → **Add** → **Custom domain** →
   `basementwaterproofingakronohio.com` (and `www.` if wanted). The domain must already be added to
   your Cloudflare account.

## Adding a new site

1. Create a sibling folder named after the domain, e.g. `example.com/`.
2. Static site: put the files in `example.com/public/` and copy
   `basementwaterproofingakronohio.com/wrangler.jsonc`, changing `name`.
3. Commit, push, then connect it in Cloudflare as above with its own root directory and watch path.

## Deploying by hand

Needs Node and a one-time `npx wrangler login`.

```bash
cd thedelightedbaker.com && pnpm install && pnpm run deploy
```

```bash
cd basementwaterproofingakronohio.com && npx wrangler deploy
```

## Notes

- `basementwaterproofingakronohio.com/EDIT_WITH_AI.md` holds the editing rules for that site. Give it to
  any AI tool before editing. It sits outside `public/`, so it is never published.
- `basementwaterproofingakronohio.com/public/.htaccess` is only for Apache hosting. `.assetsignore` keeps it
  off Cloudflare; the `html_handling` setting in `wrangler.jsonc` does the same job.
- Forms on the basement site post to Formspree, so that site needs no server code.
