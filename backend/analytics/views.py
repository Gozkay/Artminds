from collections import Counter
from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from activity.models import Favourite, UserActivity, ViewingHistory
from artworks.models import Artwork, Category
from artworks.serializers import ArtworkListSerializer
from recommendations.services import popular, user_interests


def _views(since=None, until=None):
    qs = UserActivity.objects.filter(action="view", artwork__isnull=False)
    if since:
        qs = qs.filter(created_at__gte=since)
    if until:
        qs = qs.filter(created_at__lt=until)
    return qs


@api_view(["GET"])
def overview(request):
    """Gallery-wide analytics from recorded activity (plain SQL aggregation)."""
    now = timezone.now()
    d7, d14, d30 = now - timedelta(days=7), now - timedelta(days=14), now - timedelta(days=30)
    cat_rows = (_views(d30).values("artwork__category__name", "artwork__category__slug")
                .annotate(views=Count("id")).order_by("-views"))
    cur = Counter({r["artwork__style"]: r["n"] for r in _views(d7).values("artwork__style").annotate(n=Count("id"))})
    prev = Counter({r["artwork__style"]: r["n"] for r in _views(d14, d7).values("artwork__style").annotate(n=Count("id"))})
    trends = []
    for style, n in cur.most_common(6):
        before = prev.get(style, 0)
        trends.append({"style": style, "views": n, "previous_views": before,
                       "change_pct": round((n - before) / before * 100) if before else None})
    daily = {r["d"]: r["n"] for r in _views(now - timedelta(days=13)).annotate(d=TruncDate("created_at"))
             .values("d").annotate(n=Count("id"))}
    series = []
    for i in range(13, -1, -1):
        day = (now - timedelta(days=i)).date()
        series.append({"date": day.isoformat(), "views": daily.get(day, 0)})
    return Response({
        "totals": {"artworks": Artwork.objects.count(), "categories": Category.objects.count(),
                   "views": UserActivity.objects.filter(action="view").count(), "favourites": Favourite.objects.count()},
        "popular": ArtworkListSerializer(popular(5), many=True, context={"request": request}).data,
        "category_views": [{"name": r["artwork__category__name"], "slug": r["artwork__category__slug"],
                            "views": r["views"]} for r in cat_rows],
        "style_trends": trends,
        "daily_views": series,
        "method": "SQL aggregation of recorded view events (no ML)",
    })


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def insights(request):
    """Personal statistics and plain-language insights generated from the user's own activity."""
    user, now = request.user, timezone.now()
    d7, d14, d30 = now - timedelta(days=7), now - timedelta(days=14), now - timedelta(days=30)
    hist = ViewingHistory.objects.filter(user=user)
    views_30 = list(hist.filter(viewed_at__gte=d30).select_related("artwork__category"))
    this_week = hist.filter(viewed_at__gte=d7).count()
    last_week = hist.filter(viewed_at__gte=d14, viewed_at__lt=d7).count()
    cat_counter = Counter(v.artwork.category.name for v in views_30)
    style_counter = Counter(v.artwork.style for v in views_30)
    total = sum(cat_counter.values())
    affinity = [{"name": n, "views": c, "pct": round(c / total * 100)} for n, c in cat_counter.most_common(5)] if total else []
    interests = user_interests(user)
    top = lambda kind: next((v for (k, v), _ in interests.most_common() if k == kind), None)  # noqa: E731
    notes = []
    if affinity:
        notes.append(f"{affinity[0]['name']} is your most-viewed category ({affinity[0]['pct']}% of your views in the last 30 days).")
    if this_week or last_week:
        trend = "up from" if this_week > last_week else ("down from" if this_week < last_week else "the same as")
        notes.append(f"You viewed {this_week} painting{'s' if this_week != 1 else ''} this week, {trend} {last_week} last week.")
    if top("color_family"):
        notes.append(f"Your activity leans toward {top('color_family')} tones.")
    if style_counter:
        notes.append(f"Your favourite style so far is {style_counter.most_common(1)[0][0]}.")
    if not notes:
        notes.append("Browse and favourite a few paintings and your personal insights will appear here.")
    return Response({
        "stats": {"favourites": Favourite.objects.filter(user=user).count(), "viewed_this_week": this_week,
                  "total_viewed": hist.values("artwork").distinct().count(),
                  "top_style": top("style"), "top_category": top("category")},
        "affinity": affinity,
        "insights": notes,
        "method": "Rule-based summary of your own activity",
    })
