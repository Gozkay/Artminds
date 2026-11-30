from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from activity.services import record_view

from .export import export_response
from .models import Artwork
from .serializers import ArtworkDetailSerializer


def _queryset():
    return Artwork.objects.select_related("artist", "category").prefetch_related("tags")


@api_view(["GET"])
def artwork_detail(request, pk):
    artwork = get_object_or_404(_queryset(), pk=pk)
    record_view(artwork, request.user if request.user.is_authenticated else None)
    artwork.refresh_from_db(fields=["view_count"])
    if not artwork.ai_summary:
        from assistant.summaries import ensure_summary
        ensure_summary(artwork)
    return Response(ArtworkDetailSerializer(artwork, context={"request": request}).data)


@api_view(["GET"])
def artwork_export(request, pk):
    kind = request.query_params.get("type", "pdf").lower()
    if kind not in ("pdf", "docx"):
        return Response({"detail": "type must be 'pdf' or 'docx'."}, status=status.HTTP_400_BAD_REQUEST)
    artwork = get_object_or_404(_queryset(), pk=pk)
    if not artwork.ai_summary:
        from assistant.summaries import ensure_summary
        ensure_summary(artwork)
    return export_response(artwork, kind)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def artwork_regenerate_summary(request, pk):
    from assistant.summaries import ensure_summary
    artwork = get_object_or_404(_queryset(), pk=pk)
    ensure_summary(artwork, force=True)
    return Response({"ai_summary": artwork.ai_summary, "ai_summary_source": artwork.ai_summary_source})
