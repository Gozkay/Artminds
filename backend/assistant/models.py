from django.conf import settings
from django.db import models


class ChatConversation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    title = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class ChatMessage(models.Model):
    conversation = models.ForeignKey(ChatConversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10)  # user | assistant
    content = models.TextField()
    artwork_ids = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=10, blank=True)  # llm | rules
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class ArtworkEmbedding(models.Model):
    """Stored embedding vector from an embeddings API (not used by the local backend)."""
    artwork = models.OneToOneField("artworks.Artwork", on_delete=models.CASCADE, related_name="embedding")
    model = models.CharField(max_length=120)
    text_hash = models.CharField(max_length=64)
    vector = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)
