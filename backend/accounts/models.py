from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    preferred_categories = models.ManyToManyField("artworks.Category", blank=True)
    preferred_styles = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"Profile of {self.user}"


def get_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile
