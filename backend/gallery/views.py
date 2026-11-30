from django.db.models import Count
from rest_framework.decorators import api_view
from rest_framework.generics import ListAPIView
from rest_framework.response import Response

from artworks.models import Artwork, Category
from artworks.serializers import ArtworkListSerializer, CategorySerializer

from .filters import apply_sort, base_queryset, filter_queryset


class ArtworkListView(ListAPIView):
    serializer_class = ArtworkListSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = filter_queryset(
            base_queryset(),
            categories=p.getlist("category"), styles=p.getlist("style"), surfaces=p.getlist("surface"),
            mediums=p.getlist("medium"), colors=p.getlist("color"), tags=p.getlist("tag"),
            keywords=[w for w in (p.get("q") or "").split() if w],
        )
        return apply_sort(qs, p.get("sort", "popular"))


@api_view(["GET"])
def category_list(request):
    cats = Category.objects.all()
    return Response(CategorySerializer(cats, many=True, context={"request": request}).data)


@api_view(["GET"])
def filter_options(request):
    """Facet values (with counts) used to build the gallery filter sidebar."""
    def facet(field):
        rows = Artwork.objects.values(field).annotate(n=Count("id")).order_by("-n", field)
        return [{"value": r[field], "count": r["n"]} for r in rows if r[field]]
    return Response({
        "categories": [{"value": c.slug, "label": c.name, "count": c.artworks.count()} for c in Category.objects.all()],
        "styles": facet("style"),
        "surfaces": facet("surface"),
        "mediums": facet("medium"),
        "colors": facet("color_family"),
        "sorts": [{"value": "popular", "label": "Most popular"}, {"value": "trending", "label": "Trending this week"},
                  {"value": "newest", "label": "Newest"}, {"value": "title", "label": "Title A-Z"}],
    })
