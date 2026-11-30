"""Image analysis for uploaded paintings.

What is REAL here:
  * Dominant colours: OpenCV k-means clustering on the image pixels.
  * Feature vector: OpenCV HSV colour histogram + Canny edge density + Laplacian texture + brightness/contrast.
  * Default style/category: k-NN vote over the gallery catalogue using those features. This is a similarity
    heuristic, NOT a trained deep-learning classifier, and the response says so.
  * If an LLM provider with vision is configured, style/category come from that model instead
    (method "vision-llm"); colours and similar paintings still come from OpenCV.
"""
import base64
import io
from collections import defaultdict

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from artworks.colors import family_from_clusters, rgb_to_hex
from artworks.models import Artwork, Category
from assistant import llm

from .models import ArtworkFeature

ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 36_000_000
MIN_SIDE = 64
KNN_METHOD = "k-NN over OpenCV colour/edge/texture features (similarity heuristic, not a deep-learning model)"


class InvalidImage(ValueError):
    pass


def load_image(fileobj):
    """Validate an uploaded file and return (PIL RGB image, raw bytes, media_type)."""
    data = fileobj.read()
    if not data:
        raise InvalidImage("The uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise InvalidImage("Image is too large. The maximum size is 10 MB.")
    try:
        probe = Image.open(io.BytesIO(data))
        fmt = probe.format
        probe.verify()
        im = Image.open(io.BytesIO(data))
        if fmt not in ALLOWED_FORMATS:
            raise InvalidImage("Unsupported image type. Upload a JPG, PNG or WEBP file.")
        w, h = im.size
        if w * h > MAX_PIXELS:
            raise InvalidImage("Image dimensions are too large.")
        if min(w, h) < MIN_SIDE:
            raise InvalidImage(f"Image is too small. Each side must be at least {MIN_SIDE} pixels.")
        im = im.convert("RGB")
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise InvalidImage("The file is not a valid image.")
    return im, data, ALLOWED_FORMATS[fmt]


def _small(im, side):
    copy = im.copy()
    copy.thumbnail((side, side))
    return np.asarray(copy.convert("RGB"))


def dominant_colors(im, k=5):
    px = _small(im, 128).reshape(-1, 3).astype(np.float32)
    unique = np.unique(px, axis=0)
    k = max(1, min(k, len(unique)))
    cv2.setRNGSeed(0)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(px, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k).astype(float)
    order = np.argsort(-counts)
    return [{"hex": rgb_to_hex(centers[i]), "pct": round(float(counts[i] / counts.sum() * 100), 1)} for i in order]


def feature_vector(im):
    small = _small(im, 160)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 3, 3], [0, 180, 0, 256, 0, 256]).flatten()
    hist = hist / (hist.sum() + 1e-9)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    edge = float(cv2.Canny(gray, 80, 160).mean() / 255)
    texture = float(min(cv2.Laplacian(gray, cv2.CV_64F).var() / 2000, 1))
    scalars = np.array([edge * 2, texture, gray.mean() / 255, gray.std() / 128, hsv[..., 1].mean() / 255])
    return np.concatenate([hist * 3.0, scalars * 0.5]).tolist()


def ensure_features():
    """Compute missing catalogue feature vectors; returns how many were created."""
    done = set(ArtworkFeature.objects.values_list("artwork_id", flat=True))
    created = 0
    for art in Artwork.objects.exclude(pk__in=done):
        if not art.image:
            continue
        with Image.open(art.image.path) as im:
            ArtworkFeature.objects.update_or_create(artwork=art, defaults={"vector": feature_vector(im.convert("RGB"))})
        created += 1
    return created


def _neighbours(vec, limit):
    feats = list(ArtworkFeature.objects.select_related("artwork__category", "artwork__artist"))
    if not feats:
        return []
    q = np.array(vec)
    scored = []
    for f in feats:
        v = np.array(f.vector)
        if v.shape == q.shape:
            scored.append((float(np.linalg.norm(q - v)), f.artwork))
    scored.sort(key=lambda t: t[0])
    return scored[:limit]


def classify_knn(vec, k=5):
    ensure_features()
    near = _neighbours(vec, k)
    if not near:
        return None
    cat_votes, style_votes = defaultdict(float), defaultdict(float)
    for dist, art in near:
        w = 1.0 / (dist + 0.05)
        cat_votes[art.category.slug] += w
        style_votes[art.style] += w
    total = sum(cat_votes.values())
    cat = max(cat_votes, key=cat_votes.get)
    style = max(style_votes, key=style_votes.get)
    return {"category": cat, "style": style, "confidence": round(cat_votes[cat] / total, 2), "method": KNN_METHOD}


def classify_vision(data, media_type):
    """Style/category from a vision-capable LLM (only when configured)."""
    cats = [c.slug for c in Category.objects.all()]
    styles = list(Artwork.objects.order_by().values_list("style", flat=True).distinct())
    system = ("You classify paintings. Respond with ONLY JSON: {\"category\": <one of the allowed categories>, "
              "\"style\": <the closest art style name>, \"confidence\": <0 to 1>}. Allowed categories: "
              f"{', '.join(cats)}. Preferred style names (use the closest, or another recognised art style): {', '.join(styles)}.")
    b64 = base64.b64encode(data).decode()
    out = llm.complete_json(system, [{"role": "user", "content": "Classify this painting."}], image=(b64, media_type))
    cat = str(out.get("category", "")).lower()
    if cat not in cats:
        raise llm.LLMError("Model returned an unknown category.")
    conf = out.get("confidence")
    conf = round(float(conf), 2) if isinstance(conf, (int, float)) and 0 <= conf <= 1 else None
    return {"category": cat, "style": str(out.get("style", ""))[:80], "confidence": conf,
            "method": f"vision-llm ({llm.provider()}: {llm.model_name()})"}


def analyze(fileobj):
    """Full analysis pipeline. Returns a plain dict (before persistence)."""
    im, data, media = load_image(fileobj)
    colors = dominant_colors(im)
    vec = feature_vector(im)
    verdict = None
    if llm.is_configured():
        try:
            verdict = classify_vision(data, media)
        except llm.LLMError:
            verdict = None
    if verdict is None:
        verdict = classify_knn(vec)
    similar = [a for _, a in _neighbours(vec, 6)]
    return {
        "colors": colors,
        "color_family": family_from_clusters(colors),
        "verdict": verdict,
        "similar": similar,
        "raw": data,
        "media_type": media,
    }
