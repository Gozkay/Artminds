from django.db.models import F

from .models import UserActivity, ViewingHistory


def record_view(artwork, user=None):
    from artworks.models import Artwork
    Artwork.objects.filter(pk=artwork.pk).update(view_count=F("view_count") + 1)
    UserActivity.objects.create(user=user, artwork=artwork, action="view")
    if user is not None:
        ViewingHistory.objects.create(user=user, artwork=artwork)


def record_activity(user, action, artwork=None, detail=None):
    UserActivity.objects.create(user=user, artwork=artwork, action=action, detail=detail or {})


def recently_viewed(user, limit=12):
    """Distinct artworks, most recently viewed first."""
    from artworks.models import Artwork
    seen, ordered = set(), []
    for row in ViewingHistory.objects.filter(user=user).order_by("-viewed_at").values_list("artwork_id", flat=True)[:300]:
        if row not in seen:
            seen.add(row)
            ordered.append(row)
        if len(ordered) >= limit:
            break
    by_id = {a.id: a for a in Artwork.objects.filter(id__in=ordered).select_related("artist", "category").prefetch_related("tags")}
    return [by_id[i] for i in ordered if i in by_id]
