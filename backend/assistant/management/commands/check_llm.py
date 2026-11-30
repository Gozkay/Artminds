"""Check the configured LLM provider against every AI feature in ArtMind.

Usage: python manage.py check_llm
"""
from django.core.management.base import BaseCommand

from artworks.models import Artwork
from assistant import llm
from assistant.chat import respond
from assistant.query_parser import parse_llm
from assistant.summaries import llm_summary


class Command(BaseCommand):
    help = "Verify the LLM connection and each LLM-backed feature."

    def _step(self, name, fn):
        try:
            detail = fn()
            self.stdout.write(self.style.SUCCESS(f"PASS  {name}") + (f": {detail}" if detail else ""))
            return True
        except Exception as exc:  # report every failure, never crash the checker
            self.stdout.write(self.style.ERROR(f"FAIL  {name}: {type(exc).__name__}: {str(exc)[:300]}"))
            return False

    def handle(self, *args, **opts):
        from assistant import semantic
        if semantic.api_available():
            self._step("Embeddings API", lambda: f"{len(semantic.embed_texts(['calm blue sea'])[0])} dimensions, model {semantic.settings.EMBEDDING_MODEL}")
        else:
            self.stdout.write("Semantic search: local TF-IDF + LSA index (set EMBEDDING_MODEL and a key to use embeddings)\n")
        if not llm.is_configured():
            self.stdout.write(self.style.WARNING(
                "No LLM configured. Set LLM_PROVIDER and the matching API key in backend/.env, then restart."))
            return
        self.stdout.write(f"Provider: {llm.provider()}   Model: {llm.model_name()}\n")
        art = Artwork.objects.select_related("artist", "category").first()
        results = [
            self._step("Basic completion", lambda: llm.complete("Reply with the single word OK.", [{"role": "user", "content": "ping"}], 10)),
            self._step("Search interpretation (JSON)", lambda: parse_llm("moody blue abstract paintings on canvas")),
            self._step("Assistant reply", lambda: respond("Suggest some calm landscape paintings", [])["reply"][:160]),
        ]
        if art:
            results.append(self._step("Artwork summary", lambda: llm_summary(art)[:160]))
            def vision():
                from recognition.services import classify_vision
                with open(art.image.path, "rb") as fh:
                    return classify_vision(fh.read(), "image/jpeg")
            results.append(self._step("Image classification (needs a vision-capable model)", vision))
        else:
            self.stdout.write(self.style.WARNING("No artworks found; run seed_data to test summaries and vision."))
        self.stdout.write("\n" + ("All checks passed." if all(results) else "Some checks failed. Fix the model name/key and rerun; the app falls back to rule-based mode meanwhile."))
