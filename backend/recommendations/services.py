"""Content-based recommendation engine.

This is rule-based / heuristic scoring over artwork attributes (category, style,
colour family, tags, medium, surface) weighted by the user's favourites, viewing
history and stated preferences. It is NOT a trained machine-learning model.
"""
import math
from collections import Counter
from datetime import timedelta

from django.db.models import Count, F, Sum
from django.utils import timezone

from accounts.models import get_profile
from activity.models import Favourite, UserActivity, ViewingHistory
from artworks.models import Artwork

WEIGHTS = {"category": 3.0, "style": 2.0, "color_family": 1.5, "tag": 1.0, "medium": 0.5, "surface": 0.3}

COLLECTION_TITLES = {
    "blue": "Calm Blues", "red": "Crimson Moods", "yellow": "Golden Light", "green": "Green Retreats",
    "teal": "Sea and Sky Tones", "orange": "Warm Horizons", "purple": "Violet Dreams", "pink": "Soft Blossoms",
    "brown": "Earth Tones", "neutral": "Quiet Neutrals",
}


def _qs():
    return Artwork.objects.select_related("artist", "category").prefetch_related("tags")


def _features(a):
    feats = {("category", a.category.slug): None, ("style", a.style): None, ("color_family", a.color_family): None,
             ("medium", a.medium): None, ("surface", a.surface): None}
    for t in a.tags.all():
        feats[("tag", t.name)] = None
    return list(feats)


def similarity(a, b):
    score, shared = 0.0, []
    fa, fb = set(_features(a)), set(_features(b))
    for kind, value in fa & fb:
        score += WEIGHTS[kind]
        shared.append((kind, value))
    return score, shared


def _reason(shared):
    shared = sorted(shared, key=lambda kv: -WEIGHTS[kv[0]])
    bits = []
    for kind, value in shared[:2]:
        if kind == "category":
            bits.append(f"same category ({value.title()})")
        elif kind == "style":
            bits.append(f"similar style ({value})")
        elif kind == "color_family":
            bits.append(f"similar colours ({value})")
        elif kind == "tag":
            bits.append(f"shared theme ({value})")
    return ("Matches: " + ", ".join(bits)) if bits else "Related work"


def similar_artworks(artwork, limit=6):
    ranked = []
    for other in _qs().exclude(pk=artwork.pk):
        score, shared = similarity(artwork, other)
        if score > 0:
            ranked.append((score + math.log1p(other.view_count) * 0.05, other, shared))
    ranked.sort(key=lambda t: -t[0])
    return [(a, _reason(s)) for _, a, s in ranked[:limit]]


def user_interests(user):
    """Counter keyed by (kind, value) built from favourites, history and stated preferences."""
    interests = Counter()
    for fav in Favourite.objects.filter(user=user).select_related("artwork__category").prefetch_related("artwork__tags"):
        for key in _features(fav.artwork):
            interests[key] += 3
    recent = ViewingHistory.objects.filter(user=user).select_related("artwork__category") \
        .prefetch_related("artwork__tags").order_by("-viewed_at")[:60]
    for view in recent:
        for key in _features(view.artwork):
            interests[key] += 1
    profile = get_profile(user)
    for slug in profile.preferred_categories.values_list("slug", flat=True):
        interests[("category", slug)] += 4
    for style in profile.preferred_styles:
        interests[("style", style)] += 4
    return interests


def popular(limit=8):
    return list(_qs().annotate(fav_n=Count("favourites", distinct=True))
                .annotate(score=F("view_count") + 5 * F("fav_n")).order_by("-score", "id")[:limit])


def recommend_for_user(user, limit=8):
    """Returns (personalised: bool, [(artwork, reason)])."""
    if user is None or not user.is_authenticated:
        return False, [(a, "Popular right now") for a in popular(limit)]
    interests = user_interests(user)
    if not interests:
        return False, [(a, "Popular right now") for a in popular(limit)]
    owned = set(Favourite.objects.filter(user=user).values_list("artwork_id", flat=True))
    ranked = []
    for a in _qs().exclude(pk__in=owned):
        score, best = 0.0, None
        for kind, value in _features(a):
            contribution = WEIGHTS[kind] * interests.get((kind, value), 0)
            score += contribution
            if best is None or contribution > best[0]:
                best = (contribution, kind, value)
        score += math.log1p(a.view_count) * 0.1
        ranked.append((score, a, best))
    ranked.sort(key=lambda t: -t[0])
    out = []
    for score, a, best in ranked[:limit]:
        reason = "Popular right now"
        if best and best[0] > 0:
            _, kind, value = best
            reason = {"category": f"Because you like {str(value).title()} paintings",
                      "style": f"Because you like the {value} style",
                      "color_family": f"Matches your interest in {value} tones",
                      "tag": f"You've shown interest in '{value}'",
                      "medium": f"You tend to view {value} works",
                      "surface": f"You tend to view works on {value}"}[kind]
        out.append((a, reason))
    return True, out


def trending_categories(days=7, limit=6):
    since = timezone.now() - timedelta(days=days)
    rows = (UserActivity.objects.filter(action="view", created_at__gte=since, artwork__isnull=False)
            .values("artwork__category__slug", "artwork__category__name").annotate(views=Count("id"))
            .order_by("-views")[:limit])
    result = [{"slug": r["artwork__category__slug"], "name": r["artwork__category__name"], "views": r["views"],
               "basis": f"last {days} days"} for r in rows]
    if result:
        return result
    rows = (Artwork.objects.values("category__slug", "category__name").annotate(views=Sum("view_count"))
            .order_by("-views")[:limit])
    return [{"slug": r["category__slug"], "name": r["category__name"], "views": r["views"] or 0,
             "basis": "all time"} for r in rows]


def curated_collections(user=None, limit=4):
    """Groups of artworks built from the user's top colour families/styles (or gallery-wide trends)."""
    personal = bool(user is not None and user.is_authenticated)
    interests = user_interests(user) if personal else Counter()
    if not interests:
        personal = False
        for a in popular(20):
            for key in _features(a):
                interests[key] += 1
    fams = [v for (k, v), _ in interests.most_common() if k == "color_family" and v][:limit]
    styles = [v for (k, v), _ in interests.most_common() if k == "style"][:2]
    collections = []
    for fam in fams:
        arts = list(_qs().filter(color_family=fam).order_by("-view_count")[:6])
        if arts:
            collections.append({"title": COLLECTION_TITLES.get(fam, fam.title()),
                                "description": f"Paintings dominated by {fam} tones.", "artworks": arts})
    for style in styles:
        arts = list(_qs().filter(style=style).order_by("-view_count")[:6])
        if arts:
            collections.append({"title": f"{style} Essentials", "description": f"A closer look at the {style} style.",
                                "artworks": arts})
    return personal, collections[:limit]
