from django.core.management.base import BaseCommand

from assistant import semantic


class Command(BaseCommand):
    help = "Embed all artworks with the embeddings API (only when EMBEDDING_MODEL and a key are configured)."

    def handle(self, *args, **opts):
        if not semantic.api_available():
            self.stdout.write("Embeddings API not configured: semantic search uses the local TF-IDF + LSA index (nothing to build).")
            return
        self.stdout.write(f"Embedded {semantic.ensure_embeddings()} artworks with {semantic.settings.EMBEDDING_MODEL}.")
