from django.conf import settings
from django.db import models


class ArtworkFeature(models.Model):
    """Cached OpenCV feature vector (colour histogram + edge/texture stats) for a catalogue artwork."""
    artwork = models.OneToOneField("artworks.Artwork", on_delete=models.CASCADE, related_name="feature")
    vector = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)


class ArtworkAnalysis(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="analyses")
    image = models.ImageField(upload_to="uploads/")
    detected_style = models.CharField(max_length=80, blank=True)
    detected_category = models.ForeignKey("artworks.Category", null=True, blank=True, on_delete=models.SET_NULL)
    dominant_colors = models.JSONField(default=list, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    method = models.CharField(max_length=120, blank=True)
    result = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "artwork analyses"
