from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from artworks.models import Artwork
from artworks.serializers import ArtworkListSerializer

from . import services


def _with_reasons(pairs, request):
    arts = [a for a, _ in pairs]
    data = ArtworkListSerializer(arts, many=True, context={"request": request}).data
    for item, (_, reason) in zip(data, pairs):
        item["reason"] = reason
    return data


def _limit(request, default=8):
    try:
        return max(1, min(int(request.query_params.get("limit", default)), 24))
    except ValueError:
        return default


@api_view(["GET"])
def recommended(request):
    personalised, pairs = services.recommend_for_user(request.user, _limit(request))
    return Response({"personalized": personalised, "method": "rule-based content scoring",
                     "results": _with_reasons(pairs, request)})


@api_view(["GET"])
def similar(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    return Response(_with_reasons(services.similar_artworks(artwork, _limit(request, 6)), request))


@api_view(["GET"])
def popular(request):
    pairs = [(a, "Popular right now") for a in services.popular(_limit(request))]
    return Response(_with_reasons(pairs, request))


@api_view(["GET"])
def trending(request):
    return Response(services.trending_categories())


@api_view(["GET"])
def collections(request):
    personalised, cols = services.curated_collections(request.user)
    ctx = {"request": request}
    return Response({
        "personalized": personalised,
        "method": "rule-based curation by colour family and style",
        "collections": [{"title": c["title"], "description": c["description"],
                         "artworks": ArtworkListSerializer(c["artworks"], many=True, context=ctx).data} for c in cols],
    })
