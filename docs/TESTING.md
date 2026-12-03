# Testing

## Automated backend suite

Run with `python manage.py test tests`. The last recorded result was 34 tests passing on **PostgreSQL 16** and SQLite. That historical suite result has not been rerun after the latest OpenRouter response-handling change in this workspace.

| Area | What is checked |
|---|---|
| Health | `/api/health/` reports backend and database |
| Auth | Register, login by username or email, logout invalidates token, duplicate username/email, weak/short password, hashed password storage, protected endpoints return 401, profile preference update |
| Gallery | List ordering, every filter, sort, page size, categories with counts, facet endpoint |
| Details | 200 and 404, view counter increments, required fields present, summary generated and labelled |
| Export | PDF and DOCX bytes returned, invalid type rejected |
| Favourites / history | Add (idempotent), list, remove, auth required, 404; history newest-first and de-duplicated |
| Recommendations | Similar excludes itself and ranks same category first; anonymous gets popular; preferences and favourites change results; popular/trending/collections |
| Search | Rule parser on the brief's example queries; endpoint; relaxation when nothing matches; empty query rejected; LLM output validated (invented values dropped) |
| Assistant | Rule-based answers (discovery, explanation, status); empty/oversize messages rejected; saved conversations are per user; LLM path and fallback on LLM error (mocked) |
| Recognition | Valid upload returns colours/category/similar; empty, corrupt, too small, too large and unsupported files rejected; history needs auth; vision-LLM path (mocked) |
| Analytics | Overview totals and 14-day series; personal insights |
| Semantic search | Local index ranks by meaning (calm/warm/tender queries), nonsense returns nothing; search endpoint returns `related` and reranks when theme words are dropped; chat falls back to meaning; embeddings-API backend stores vectors, re-embeds only the query, and falls back to local on API error (HTTP mocked) |
| LLM provider | OpenRouter selection, endpoint, auth header and default model (mocked HTTP); rules mode when no key is set |

## Browser smoke test (`scripts/e2e_smoke.py`, Playwright + Chromium)
Logged in as the demo user and checked: dashboard renders, NL search returns results, favourite toggle on a details page, assistant answers a query, recognition upload returns results, no horizontal scrolling at 390 px width, no JavaScript errors and no failing API calls. Screenshots are in `docs/screenshots/`. This run found and fixed two real bugs (an effect returning a non-function in `App.jsx`, and a CSS layering issue that kept the mobile Filters button visible on desktop).

## Local setup and live AI verification (3 December 2026)

- `python manage.py check`: passed.
- `python manage.py migrate --check`: passed; the PostgreSQL schema is current.
- `npm run build`: passed.
- `python manage.py check_llm`: all five live OpenRouter checks passed using `nvidia/nemotron-3.5-super-vl:free` (basic completion, search interpretation, assistant reply, artwork summary and vision classification).
- PostgreSQL was initialized and seeded with 24 generated sample artworks and OpenCV feature vectors.
- The local semantic search remains TF-IDF + LSA; the embeddings API was not enabled.

## Not verified
- The full automated backend suite and browser smoke test after the latest OpenRouter client change.
- Real calls to Anthropic/OpenAI or the embeddings API. Only the configured OpenRouter free vision-capable model was checked live.
- Semantic ranking quality on a catalogue other than the 24-painting sample (no relevance benchmark was run).
- Browsers other than Chromium; physical devices; formal accessibility audit (semantic HTML, labels, focus styles and a skip link are implemented).
- Load/performance testing and production deployment.
