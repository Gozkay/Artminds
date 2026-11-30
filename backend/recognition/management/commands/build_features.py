from django.core.management.base import BaseCommand

from recognition.services import ensure_features


class Command(BaseCommand):
    help = "Compute OpenCV feature vectors for catalogue artworks that do not have one yet."

    def handle(self, *args, **options):
        self.stdout.write(f"Created {ensure_features()} feature vectors.")
