from django.core.files.base import ContentFile
from rest_framework import permissions
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from activity.services import record_activity
from artworks.models import Category
from artworks.serializers import ArtworkListSerializer

from . import services
from .models import ArtworkAnalysis

NOTE = ("Dominant colours are computed with OpenCV k-means. Style and category are estimated; treat them as "
        "suggestions, not authoritative identification.")


def _payload(analysis, similar, request):
    cat = analysis.detected_category
    return {
        "id": analysis.id,
        "image": request.build_absolute_uri(analysis.image.url),
        "style": analysis.detected_style,
        "category": {"name": cat.name, "slug": cat.slug} if cat else None,
        "dominant_colors": analysis.dominant_colors,
        "color_family": analysis.result.get("color_family", ""),
        "confidence": analysis.confidence,
        "method": analysis.method,
        "note": NOTE,
        "similar": ArtworkListSerializer(similar, many=True, context={"request": request}).data,
        "created_at": analysis.created_at,
    }


class AnalyzeView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    throttle_scope = "recognition"

    def post(self, request):
        upload = request.FILES.get("image")
        if upload is None:
            return Response({"detail": "Attach an image file in the 'image' field."}, status=400)
        try:
            out = services.analyze(upload)
        except services.InvalidImage as exc:
            return Response({"detail": str(exc)}, status=400)
        verdict = out["verdict"] or {}
        category = Category.objects.filter(slug=verdict.get("category")).first()
        analysis = ArtworkAnalysis(
            user=request.user if request.user.is_authenticated else None,
            detected_style=verdict.get("style", ""), detected_category=category,
            dominant_colors=out["colors"], confidence=verdict.get("confidence"),
            method=verdict.get("method", "colour analysis only (catalogue empty)"),
            result={"color_family": out["color_family"], "similar_ids": [a.id for a in out["similar"]]})
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[out["media_type"]]
        analysis.image.save(f"upload.{ext}", ContentFile(out["raw"]), save=False)
        analysis.save()
        record_activity(analysis.user, "upload", detail={"analysis_id": analysis.id})
        return Response(_payload(analysis, out["similar"], request), status=201)


class HistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from artworks.models import Artwork
        rows = ArtworkAnalysis.objects.filter(user=request.user).select_related("detected_category")[:20]
        out = []
        for a in rows:
            ids = a.result.get("similar_ids", [])[:4]
            sim = list(Artwork.objects.filter(id__in=ids).select_related("artist", "category").prefetch_related("tags"))
            out.append(_payload(a, sim, request))
        return Response(out)
