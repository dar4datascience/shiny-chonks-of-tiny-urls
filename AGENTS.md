# AGENTS.md

## Layout

- `redirects.json`: the data. Edited day to day.
- `src/`: TypeScript Cloudflare Worker (`redirects.ts` is pure and unit-tested).
- `scripts/make_qr_sheets.py`: A4 QR sheet generator (uv project, `tests/` for pytest).

## Commands

Worker:

- `npm ci`
- `npm run typecheck`
- `npm test`
- `npm run dev` (local server on :8787)
- `npx wrangler deploy --dry-run --outdir /tmp/tiny-urls-dist` (bundle check; never deploy by hand)

QR script:

- `uv sync --locked`
- `uv run ruff check` and `uv run ruff format --check`
- `uv run pytest`
- `uv run scripts/make_qr_sheets.py`

## Rules

- Validation rules for `redirects.json` live in both `src/redirects.ts` (`validateRedirects`) and
  `scripts/make_qr_sheets.py` (`validate`). Keep them in sync and update tests on both sides.
- Supply chain: install with a cutoff 7 days back (`npm install --before=<date>`,
  `uv add --exclude-newer <date>`) and commit `package-lock.json` and `uv.lock`.
- Commits: Conventional Commits (`type(scope): lowercase imperative summary`). No AI attribution
  or co-author trailers. Do not push unless asked.
