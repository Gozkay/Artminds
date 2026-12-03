# ArtMind: AI-Driven Digital Painting Gallery (Aptech eProject)

A full-stack web application: **React + Vite + Tailwind CSS** frontend, **Django REST Framework** backend, **PostgreSQL** database.
It implements the nine modules of the Aptech brief (recommendations, assistant, categorisation, image recognition, intelligent search,
details page, dashboard, smart gallery, analytics).

![Home](docs/screenshots/home.jpg)

## What is genuinely "AI" here (read this before the demo)

| Feature | What actually runs | Needs an API key? |
|---|---|---|
| Recommendations, similar works, curated collections | **Rule-based content scoring** over category/style/colour/tags, weighted by favourites, views and preferences. Not a trained ML model. | No |
| Dominant colours | **OpenCV k-means** clustering of image pixels. Real image processing. | No |
| Style/category of an uploaded painting | **k-NN over OpenCV features** (HSV histogram, edge density, texture) against the gallery catalogue. A similarity heuristic, **not deep learning**; the UI says so. If a vision-capable LLM key is set, the LLM classifies instead (`method` field says which). | Optional |
| Natural-language search | **Rule-based parser** (vocabulary + catalogue styles) by default; an **LLM parser** when a key is set. Output values are validated against real catalogue values. The UI shows which one was used. | Optional |
| Semantic search ("peaceful", "stormy", "something tender") | **Local TF-IDF + latent semantic analysis** index over each painting's text plus a small hand-written mood vocabulary; offline, no key. It is classical information retrieval, **not neural embeddings**. With `EMBEDDING_MODEL` and an OpenAI/OpenRouter key it uses **real embeddings** stored in the database, falling back to local on any error. The UI labels which one ranked the results. | Optional |
| Art assistant chatbot | **Rule-based responder** (intent + search + built-in knowledge base) by default; an **LLM** grounded only on catalogue records retrieved for the question when a key is set. | Optional |
| Artwork summaries | Template built from metadata by default; LLM-written when a key is set. Label shown on the page. | Optional |
| Analytics / insights | SQL aggregation of recorded view events and plain-language rules. No ML. | No |

For a no-cost starting point, create an OpenRouter key and set `OPENROUTER_API_KEY` in `backend/.env`, with `LLM_PROVIDER=openrouter` and `LLM_MODEL=nvidia/nemotron-3.5-super-vl:free`. This free model supports chat and image understanding. Free models have usage limits and can be temporarily unavailable; check OpenRouter's current model list if this model changes. You can choose a different OpenRouter model by changing `LLM_MODEL`. Keys stay on the server and `.env` is git-ignored. Restart Django after changing them.
Semantic embeddings are separate from the chat model. To use an embeddings API instead of the local TF-IDF + LSA index, configure a compatible `EMBEDDING_MODEL` and provider key, then run `python manage.py build_embeddings`. The selected free chat model already supports image understanding for recognition; provider and model availability can change, so check the current model listing when updating it.

## Project layout
```
artmind/
  backend/      Django project (apps: accounts, artworks, gallery, recommendations, assistant, recognition, analytics, activity)
  frontend/     React + Vite + Tailwind SPA
  database/     artmind_backup.sql (PostgreSQL dump of the seeded database)
  docs/         ArtMind_Project_Report.docx/.pdf (full project report), ARCHITECTURE.md, API.md, TESTING.md, screenshots/, diagrams/ (PNG + Graphviz sources)
  scripts/      e2e_smoke.py (Playwright browser smoke test)
```

## Setup

Prerequisites: Python 3.11+, Node 20+, PostgreSQL 14+.

### 1. Database
```sql
CREATE DATABASE artmind;
CREATE USER artmind_user WITH PASSWORD 'choose-a-strong-password';
ALTER DATABASE artmind OWNER TO artmind_user;
```

### 2. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                # then edit DB_PASSWORD and SECRET_KEY
python manage.py migrate
python manage.py seed_data --demo-users   # 24 generated sample paintings + demo accounts
python manage.py runserver          # http://127.0.0.1:8000
```
The optional SQL backup contains the schema and public sample artwork data only; it excludes user accounts, tokens, chats and activity. For a clean setup, use `migrate` + `seed_data`, which generates the artwork images locally.
For a quick look without PostgreSQL set `DB_ENGINE=sqlite` in `.env` (testing only; the specified database is PostgreSQL).

### 3. Frontend
```bash
cd frontend
npm install
cp .env.example .env                # VITE_API_URL=http://127.0.0.1:8000/api
npm run dev                         # http://localhost:5173
```

### Optional demo accounts
`python manage.py seed_data --demo-users` creates local demo accounts and sample activity. Before running it, set `ARTMIND_ADMIN_PASSWORD` and `ARTMIND_DEMO_USER_PASSWORD` in `backend/.env`. There are no default public passwords; never commit the real values.

### Tests
```bash
cd backend && python manage.py test tests        # 34 automated API tests
```

## Module map

| Aptech module | Backend | Frontend |
|---|---|---|
| 1 Recommendations | `recommendations/` | Home, Dashboard, Artwork details |
| 2 AI assistant | `assistant/chat.py`, `knowledge.py` | `/assistant` |
| 3 Categorisation | `artworks/models.py`, `gallery/` | Category cards, gallery filters |
| 4 Image recognition | `recognition/` | `/recognition` |
| 5 Intelligent search | `assistant/query_parser.py`, `search.py` | `/search`, gallery search bar |
| 6 Details page | `artworks/` (PDF/Word export) | `/artwork/:id` |
| 7 Dashboard | `analytics/insights`, `activity/` | `/dashboard` |
| 8 Smart gallery | `gallery/` | `/gallery` |
| 9 Analytics | `analytics/` | `/insights`, Home trends |

## Assumptions and deviations (items the Aptech brief does not state)
- **Demo catalogue:** the 24 paintings, 8 artists and their descriptions are **generated demo data** (images are procedurally generated, not real artworks). Replace them through the Django admin. Style/medium/surface values are invented metadata.
- **UI:** light theme follows the Stitch screens; a dark theme (from the original mockup) is available through the toggle. The earlier Next.js scaffold was not used.
- **Auth:** DRF token authentication (token kept in `localStorage`); passwords are hashed by Django. Simple, but `HttpOnly` cookies would be stronger for production.
- **Rate limits** on auth, chat and recognition endpoints (see `REST_FRAMEWORK` settings).
- Uploaded recognition images are stored under `media/uploads/`.
- Admin UI = Django admin (no custom admin dashboard).
- Semantic search quality: the local index only knows words in the catalogue plus a built-in mood vocabulary written alongside the sample data, so it looks better on the demo catalogue than it would on an arbitrary one. Real embeddings are the stronger option.
- Recommendation scoring loops over the catalogue in Python: fine for hundreds or low thousands of works, would need indexing/caching beyond that.

## Verification status
See `docs/TESTING.md`. The last recorded automated result is 34 backend tests passing on PostgreSQL 16 and SQLite, and a Playwright smoke run covering login, search, favourites, assistant, recognition and a 390 px mobile layout in Chromium. In this workspace on 3 December 2026, Django's system check and migration check passed, the frontend production build passed, and all five live OpenRouter checks passed (completion, search interpretation, assistant, summary and vision classification). The full automated suite and browser smoke test have not been rerun after the latest backend change. Embeddings API use, other browsers/devices, formal accessibility, performance and production deployment remain unverified.
