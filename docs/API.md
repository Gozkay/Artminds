# API reference

Base URL `http://127.0.0.1:8000/api`. JSON unless noted. Authenticated endpoints need `Authorization: Token <key>`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health/` | no | Backend and database status |
| POST | `/auth/register/` | no | `{username, email, password, preferred_categories?}` returns `{token, user}` |
| POST | `/auth/login/` | no | `{identifier (username or email), password}` returns `{token, user}` |
| POST | `/auth/logout/` | yes | Deletes the token |
| GET/PATCH | `/auth/me/` | yes | Profile; PATCH `{bio, preferred_categories[], preferred_styles[]}` |
| GET | `/artworks/` | no | Paginated list. Params: `category, style, color, medium, surface, tag` (repeatable), `q`, `sort` (popular, trending, newest, title), `page`, `page_size` |
| GET | `/artworks/<id>/` | no | Details incl. artist, AI summary (`ai_summary_source`: llm or template); records a view |
| GET | `/artworks/<id>/export/?type=pdf\|docx` | no | Download details as PDF or Word |
| POST | `/artworks/<id>/summary/` | yes | Regenerate the summary |
| GET | `/categories/` | no | Categories with counts and cover image |
| GET | `/filters/` | no | Facet values and counts for the filter sidebar |
| GET | `/search/?q=` | no | Natural-language search. Returns `interpreted` criteria, `source` (llm or rules), `relaxed`, `results`, plus `related` (paintings ranked by meaning, each with a `score`) and `semantic_backend` (local index or embeddings model) |
| GET/POST/DELETE | `/favourites/`, `/favourites/<id>/` | yes | List, add, remove favourites |
| GET | `/history/?limit=` | yes | Recently viewed (distinct, newest first) |
| GET | `/recommendations/` | optional | Personalised (or popular) with a `reason` per item |
| GET | `/recommendations/similar/<id>/` | no | Similar artworks |
| GET | `/recommendations/popular/` , `/trending/` , `/collections/` | optional | Popular works, trending categories, curated collections |
| POST | `/assistant/chat/` | optional | `{message, conversation_id?, history?}` returns `{reply, artworks[], source, conversation_id}` |
| GET | `/assistant/status/` | no | `mode`: llm or rules |
| GET/DELETE | `/assistant/conversations/`, `/<id>/` | yes | Saved conversations |
| POST | `/recognition/analyze/` | optional | multipart field `image` (JPG/PNG/WEBP, max 10 MB) returns colours, style, category, confidence, `method`, similar works |
| GET | `/recognition/history/` | yes | Your previous analyses |
| GET | `/analytics/overview/` | no | Totals, popular works, category views, style trends, 14-day views |
| GET | `/analytics/insights/` | yes | Your stats, category affinity, generated insights |

Errors: `400` validation (`{"detail": ...}` or field errors), `401` bad/missing token, `404` not found, `429` rate limited.
