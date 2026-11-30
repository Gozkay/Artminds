from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from artworks.models import Artwork
from artworks.serializers import ArtworkListSerializer

from .models import Favourite
from .services import recently_viewed, record_activity


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def favourites_list(request):
    arts = Artwork.objects.filter(favourites__user=request.user).select_related("artist", "category") \
        .prefetch_related("tags").order_by("-favourites__created_at")
    return Response(ArtworkListSerializer(arts, many=True, context={"request": request}).data)


@api_view(["POST", "DELETE"])
@permission_classes([permissions.IsAuthenticated])
def favourite_toggle(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    if request.method == "POST":
        _, created = Favourite.objects.get_or_create(user=request.user, artwork=artwork)
        if created:
            record_activity(request.user, "favourite", artwork)
        return Response({"is_favourite": True}, status=201 if created else 200)
    deleted, _ = Favourite.objects.filter(user=request.user, artwork=artwork).delete()
    if deleted:
        record_activity(request.user, "unfavourite", artwork)
    return Response({"is_favourite": False})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def history_list(request):
    try:
        limit = max(1, min(int(request.query_params.get("limit", 12)), 50))
    except ValueError:
        limit = 12
    arts = recently_viewed(request.user, limit)
    return Response(ArtworkListSerializer(arts, many=True, context={"request": request}).data)
