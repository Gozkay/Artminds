from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from artworks.models import Artwork


def _any_iexact(field, values):
    q = Q()
    for v in values:
        q |= Q(**{f"{field}__iexact": v})
    return q


def filter_queryset(qs, categories=None, styles=None, surfaces=None, mediums=None, colors=None,
                    tags=None, keywords=None):
    """Shared by the gallery filters and the natural-language search."""
    if categories:
        qs = qs.filter(_any_iexact("category__slug", categories))
    if styles:
        qs = qs.filter(_any_iexact("style", styles))
    if surfaces:
        qs = qs.filter(_any_iexact("surface", surfaces))
    if mediums:
        qs = qs.filter(_any_iexact("medium", mediums))
    if colors:
        qs = qs.filter(_any_iexact("color_family", colors))
    if tags:
        qs = qs.filter(_any_iexact("tags__name", tags))
    for word in keywords or []:
        qs = qs.filter(Q(title__icontains=word) | Q(artist__name__icontains=word) |
                       Q(description__icontains=word) | Q(tags__name__icontains=word) |
                       Q(style__icontains=word) | Q(category__name__icontains=word))
    return qs.distinct()


def base_queryset():
    return Artwork.objects.select_related("artist", "category").prefetch_related("tags")


def apply_sort(qs, sort):
    if sort == "newest":
        return qs.order_by("-created_at", "-id")
    if sort == "title":
        return qs.order_by("title")
    if sort == "trending":
        since = timezone.now() - timedelta(days=7)
        return qs.annotate(recent=Count("activities", filter=Q(activities__action="view",
                                                              activities__created_at__gte=since), distinct=True)) \
            .order_by("-recent", "-view_count", "id")
    return qs.order_by("-view_count", "id")
