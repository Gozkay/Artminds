from django.conf import settings
from django.db import models


class Favourite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favourites")
    artwork = models.ForeignKey("artworks.Artwork", on_delete=models.CASCADE, related_name="favourites")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "artwork")
        ordering = ["-created_at"]


class ViewingHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="viewing_history")
    artwork = models.ForeignKey("artworks.Artwork", on_delete=models.CASCADE, related_name="views")
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-viewed_at"]
        verbose_name_plural = "viewing history"


class UserActivity(models.Model):
    """Event log used by analytics and recommendations (anonymous events have user=None)."""
    ACTIONS = [("view", "view"), ("favourite", "favourite"), ("unfavourite", "unfavourite"),
               ("search", "search"), ("upload", "upload"), ("chat", "chat")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="activities")
    artwork = models.ForeignKey("artworks.Artwork", null=True, blank=True, on_delete=models.CASCADE,
                                related_name="activities")
    action = models.CharField(max_length=20, choices=ACTIONS, db_index=True)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "user activities"
