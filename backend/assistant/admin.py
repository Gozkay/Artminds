from django.contrib import admin

from .models import ArtworkEmbedding, ChatConversation, ChatMessage

admin.site.register(ChatConversation)
admin.site.register(ChatMessage)
admin.site.register(ArtworkEmbedding)
