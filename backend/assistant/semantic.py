"""Semantic (meaning-based) search over the catalogue.

Two interchangeable backends, reported to the UI in `backend`:

* local:  TF-IDF + latent semantic analysis (truncated SVD) over each painting's text, with a small
          hand-written mood/concept vocabulary used to expand the query ("peaceful" -> calm, quiet, mist ...).
          Runs offline with numpy only. It is a classical information-retrieval technique, NOT a neural
          embedding, and it only knows the words present in the catalogue plus that vocabulary.
* api:    real text embeddings from an embeddings API (OpenAI or OpenRouter), stored in the database.
          Used only when EMBEDDING_MODEL and a key are configured; any error falls back to local.
"""
import hashlib
import re

import numpy as np
import requests
from django.conf import settings

from artworks.models import Artwork

from .models import ArtworkEmbedding

STOP = set("""the and for with that this from into over under onto are was were has have had its their there then than
a an of in on at by to is it as be or but not all any some very more most such show find give see look looking want
need please paintings painting art artwork artworks picture pictures works work scene scenes something feel feeling
feels like about""".split())

# (synonyms users might type) -> (words that actually occur in painting descriptions/tags)
CONCEPTS = [
    ({"peaceful", "serene", "tranquil", "quiet", "restful", "relaxing", "soothing", "still", "gentle"},
     {"calm", "quiet", "mist", "lake", "morning", "soft", "delicate", "muted"}),
    ({"stormy", "turbulent", "dramatic", "intense", "fierce", "angry", "powerful", "wild"},
     {"intense", "bold", "energy", "dark", "red", "movement", "vibrate", "emotional"}),
    ({"warm", "cozy", "cosy", "glowing", "fiery", "hot"}, {"warm", "sunset", "amber", "gold", "autumn", "orange"}),
    ({"cold", "cool", "icy", "chilly", "wintry"}, {"blue", "teal", "mist", "night", "pale"}),
    ({"joyful", "cheerful", "happy", "bright", "playful", "lively", "sunny"},
     {"sunflowers", "yellow", "playful", "summer", "warm", "bold", "energetic"}),
    ({"melancholy", "sad", "lonely", "somber", "sombre", "wistful", "moody", "brooding"},
     {"dusk", "twilight", "muted", "quiet", "dark", "night", "blue"}),
    ({"spiritual", "divine", "holy", "sacred", "devotional", "heavenly", "reverent", "angelic"},
     {"halo", "sacred", "gold", "light", "vigil", "nativity", "procession", "ceremony"}),
    ({"romantic", "love", "tender", "loving", "affectionate", "passionate"}, {"rose", "blossom", "pink", "delicate", "red", "poppies"}),
    ({"nostalgic", "vintage", "old", "rustic", "antique", "timeless"}, {"autumn", "earth", "muted", "fisherman", "reading", "warm"}),
    ({"dreamy", "ethereal", "surreal", "mystical", "magical", "mysterious", "fantasy"},
     {"dreamlike", "mist", "violet", "twilight", "night", "haze", "glow"}),
    ({"night", "nocturnal", "midnight", "starry", "moonlit"}, {"night", "twilight", "dusk", "dark", "blue", "moon"}),
    ({"fresh", "spring", "vibrant", "blooming", "youthful", "renewal"}, {"blossom", "spring", "green", "morning", "garden", "delicate"}),
    ({"elegant", "graceful", "refined", "poised"}, {"portrait", "delicate", "rose", "woman", "calm"}),
    ({"modern", "contemporary", "geometric", "minimal", "minimalist", "graphic"}, {"shapes", "geometry", "modern", "abstract"}),
    ({"nature", "outdoors", "wilderness", "natural", "woodland"}, {"forest", "trees", "river", "pines", "reeds", "lake"}),
    ({"portrait", "person", "face", "people", "human"}, {"portrait", "woman", "fisherman", "reading", "figure"}),
    ({"sea", "ocean", "coast", "water", "beach", "seaside"}, {"sea", "lake", "river", "coast", "calm", "blue"}),
]
CONCEPT_INDEX = {}
for syns, expansion in CONCEPTS:
    for word in syns:
        CONCEPT_INDEX.setdefault(word, set()).update(expansion)

MIN_LOCAL_SCORE = 0.10
MIN_API_SCORE = 0.15


def _stem(word):
    for suf in ("ing", "ed", "es", "ly", "s"):
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[: -len(suf)]
    return word


def _tokens(text):
    return [_stem(t) for t in re.findall(r"[a-z]+", text.lower()) if len(t) > 2 and t not in STOP]


def build_text(a):
    tags = ", ".join(t.name for t in a.tags.all())
    return (f"{a.title}. {a.category.name} painting. Style: {a.style}. {a.medium} on {a.surface}. "
            f"{a.color_family} tones. Themes: {tags}. {a.description}")


def _normalise(m):
    n = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.where(n == 0, 1, n)


# ---------------------------------------------------------------- local backend
_cache = {"key": None, "index": None}


class LocalIndex:
    def __init__(self, ids, texts):
        self.ids = ids
        docs = [_tokens(t) for t in texts]
        vocab = sorted({w for d in docs for w in d})
        self.vocab = {w: i for i, w in enumerate(vocab)}
        n, v = len(docs), len(vocab)
        tf = np.zeros((n, v))
        for r, d in enumerate(docs):
            for w in d:
                tf[r, self.vocab[w]] += 1
        df = (tf > 0).sum(axis=0)
        self.idf = np.log((1 + n) / (1 + df)) + 1.0
        self.X = _normalise(np.log1p(tf) * self.idf)
        k = max(1, min(12, n - 1, v))
        _, _, vt = np.linalg.svd(self.X, full_matrices=False)
        self.Vk = vt[:k].T
        self.D = _normalise(self.X @ self.Vk)

    def query_vector(self, query):
        counts = {}
        raw = re.findall(r"[a-z]+", query.lower())
        for w in raw:
            if len(w) > 2 and w not in STOP:
                counts[_stem(w)] = counts.get(_stem(w), 0) + 1.0
            for extra in CONCEPT_INDEX.get(w, ()):
                counts[_stem(extra)] = counts.get(_stem(extra), 0) + 0.6
        q = np.zeros(len(self.vocab))
        for w, c in counts.items():
            if w in self.vocab:
                q[self.vocab[w]] = np.log1p(c) * self.idf[self.vocab[w]]
        return q

    def scores(self, query):
        q = self.query_vector(query)
        if not q.any():
            return {}
        q = q / np.linalg.norm(q)
        direct = self.X @ q
        latent = self.D @ (q @ self.Vk / (np.linalg.norm(q @ self.Vk) or 1))
        combined = 0.6 * direct + 0.4 * latent
        return {i: float(s) for i, s in zip(self.ids, combined)}


def _local_index():
    arts = list(Artwork.objects.select_related("category").prefetch_related("tags").order_by("id"))
    texts = [build_text(a) for a in arts]
    key = hashlib.sha256("\n".join(f"{a.id}:{t}" for a, t in zip(arts, texts)).encode()).hexdigest()
    if _cache["key"] != key:
        _cache.update(key=key, index=LocalIndex([a.id for a in arts], texts) if arts else None)
    return _cache["index"]


# ---------------------------------------------------------------- api backend
def _embedding_endpoint():
    chosen = (settings.LLM_PROVIDER or "").lower()
    order = [chosen] if chosen in ("openai", "openrouter") else []
    order += ["openrouter", "openai"]
    for prov in order:
        if prov == "openrouter" and settings.OPENROUTER_API_KEY:
            return "openrouter", "https://openrouter.ai/api/v1/embeddings", settings.OPENROUTER_API_KEY
        if prov == "openai" and settings.OPENAI_API_KEY:
            return "openai", "https://api.openai.com/v1/embeddings", settings.OPENAI_API_KEY
    return None


def api_available():
    if settings.EMBEDDING_BACKEND == "local" or not settings.EMBEDDING_MODEL:
        return False
    return _embedding_endpoint() is not None


def embed_texts(texts):
    prov, url, key = _embedding_endpoint()
    headers = {"Authorization": f"Bearer {key}", "content-type": "application/json"}
    if prov == "openrouter":
        headers.update({"HTTP-Referer": "http://localhost:5173", "X-Title": "ArtMind"})
    out = []
    for i in range(0, len(texts), 32):
        resp = requests.post(url, headers=headers, json={"model": settings.EMBEDDING_MODEL, "input": texts[i:i + 32]}, timeout=40)
        resp.raise_for_status()
        rows = sorted(resp.json()["data"], key=lambda r: r.get("index", 0))
        out.extend(r["embedding"] for r in rows)
    if len(out) != len(texts):
        raise ValueError("Embedding API returned an unexpected number of vectors.")
    return out


def ensure_embeddings():
    """Embed artworks that have no stored vector (or whose text changed). Returns how many were embedded."""
    model = settings.EMBEDDING_MODEL
    existing = {e.artwork_id: e for e in ArtworkEmbedding.objects.all()}
    todo = []
    for a in Artwork.objects.select_related("category").prefetch_related("tags"):
        text = build_text(a)
        h = hashlib.sha256(text.encode()).hexdigest()
        e = existing.get(a.id)
        if e is None or e.model != model or e.text_hash != h:
            todo.append((a, text, h))
    if todo:
        vectors = embed_texts([t for _, t, _ in todo])
        for (a, _, h), vec in zip(todo, vectors):
            ArtworkEmbedding.objects.update_or_create(artwork=a, defaults={"model": model, "text_hash": h, "vector": vec})
    return len(todo)


def _api_scores(query):
    ensure_embeddings()
    rows = list(ArtworkEmbedding.objects.filter(model=settings.EMBEDDING_MODEL))
    if not rows:
        return {}
    q = _normalise(np.array(embed_texts([query])[0], dtype=float))
    m = _normalise(np.array([r.vector for r in rows], dtype=float))
    return {r.artwork_id: float(s) for r, s in zip(rows, m @ q)}


# ---------------------------------------------------------------- public API
def semantic_scores(query):
    """Returns ({"id", "label", "min_score"}, {artwork_id: score}). Never raises."""
    query = (query or "").strip()
    if not query:
        return {"id": "none", "label": "No query", "min_score": 1}, {}
    if api_available():
        try:
            return ({"id": settings.EMBEDDING_MODEL, "label": f"Embeddings API ({settings.EMBEDDING_MODEL})", "min_score": MIN_API_SCORE},
                    _api_scores(query))
        except (requests.RequestException, KeyError, ValueError, IndexError, TypeError):
            pass  # fall back to the local index
    index = _local_index()
    return ({"id": "local-tfidf-lsa", "label": "Local TF-IDF + LSA index (no neural embeddings)", "min_score": MIN_LOCAL_SCORE},
            index.scores(query) if index else {})


def rank_scores(info, scores, limit=8, exclude_ids=()):
    skip = set(exclude_ids)
    ranked = [(i, s) for i, s in sorted(scores.items(), key=lambda kv: -kv[1]) if s >= info["min_score"] and i not in skip][:limit]
    arts = {a.id: a for a in Artwork.objects.filter(id__in=[i for i, _ in ranked]).select_related("artist", "category").prefetch_related("tags")}
    return [(arts[i], round(s, 3)) for i, s in ranked if i in arts]


def semantic_search(query, limit=8, exclude_ids=()):
    info, scores = semantic_scores(query)
    return info, rank_scores(info, scores, limit, exclude_ids)
