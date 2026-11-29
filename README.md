# shiny-chonks-of-tiny-urls

A tiny Cloudflare Worker (`tiny-urls`) that serves short links at
`https://redirects.dar4datascience.com/<slug>` from a plain JSON file, plus a script that prints
every short link as a QR code on A4 sheets.

## Add or change a link

Edit [`redirects.json`](redirects.json), commit and push to `main`. The deploy workflow runs the
tests and publishes the Worker, so the change is live in about a minute.

```json
{ "slug": "music", "url": "https://example.com/some/long/path", "label": "optional note" }
```

- `slug`: lowercase letters, digits and single hyphens, 1-64 characters, unique.
- `url`: absolute `http(s)` URL.
- `label`: optional, for humans only (not printed).
- No other keys are allowed. A bad edit fails the tests and blocks the deploy.

Redirects are always `302` with `Cache-Control: no-store`, so retargeting a slug takes effect
immediately and nothing is cached by browsers or CDNs. Paths are case-insensitive and a trailing
slash is ignored; query strings are not forwarded. `/` redirects to https://dar4datascience.com and
unknown slugs return `404`.

**Warning:** retargeting a slug changes where already printed QR codes go (intended). Renaming or
deleting a slug breaks printed codes: they will return `404`. This repo is public, so do not put
private links in `redirects.json`.

## Print QR sheets

```sh
uv run scripts/make_qr_sheets.py                 # all links -> output/qr-sheets.pdf
uv run scripts/make_qr_sheets.py --only music poemz
uv run scripts/make_qr_sheets.py --input other.json --output /tmp/sheets.pdf
```

Each QR code encodes the short URL (not the target), so retargeting never needs a reprint. Pages
are A4 portrait, 2 columns x 4 rows (8 codes per page), with dashed cut lines between cells.
**Print at "Actual size / 100%", not "Fit to page".**

## Local development

```sh
npm ci
npm run dev                      # wrangler dev on http://localhost:8787
curl -I localhost:8787/music
npm run typecheck && npm test
```

## One-time Cloudflare setup

1. Create a Cloudflare API token from the "Edit Cloudflare Workers" template, scoped to the account
   and the `dar4datascience.com` zone. It must include **Zone > Workers Routes > Edit**.
2. Add the repository secrets:
   ```sh
   gh secret set CLOUDFLARE_API_TOKEN -R dar4datascience/shiny-chonks-of-tiny-urls
   gh secret set CLOUDFLARE_ACCOUNT_ID -R dar4datascience/shiny-chonks-of-tiny-urls
   ```
3. Make sure no DNS record already exists for `redirects.dar4datascience.com`; a Custom Domain
   cannot be created over a CNAME.
4. Push to `main`. The deploy workflow creates the Custom Domain, DNS record and certificate.
