import os
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image

from accounts.models import get_profile
from activity.models import Favourite, UserActivity, ViewingHistory
from artworks import art_generator
from artworks.colors import family_from_clusters
from artworks.models import Artist, Artwork, Category, Tag
from recognition.services import dominant_colors, ensure_features

CATEGORIES = [
    ("Abstract", "abstract", "Colour, shape and texture without a literal subject."),
    ("Landscape", "landscape", "Mountains, coasts, skies and open country."),
    ("Flower", "flower", "Floral studies, gardens and blossoms."),
    ("Nature", "nature", "Forests, rivers and wild places."),
    ("Figurative", "figurative", "Portraits and the human figure."),
    ("Religious", "religious", "Sacred imagery, icons and devotional scenes."),
]

ARTISTS = [
    ("Elena Marchetti", "Italy"), ("Kofi Mensah", "Ghana"), ("Anika Rahman", "Bangladesh"), ("Tomas Ibarra", "Mexico"),
    ("Chidi Okafor", "Nigeria"), ("Mei Lin Zhou", "China"), ("Lars Eriksen", "Norway"), ("Sofia Petrova", "Bulgaria"),
]

# (title, artist#, category, style, surface, medium, palette, description, tags)
# Palette roles differ per category; see artworks/art_generator.py.
SPECS = [
    ("Blue Hour Coast", 0, "landscape", "Impressionist", "Canvas", "Oil", ["#0b1b3a", "#4f86c6", "#274c7a", "#17325c", "#0e2342", "#f6e7b4"], "A quiet coastline at dusk, where deep blue ridges fall into a still bay under a pale light.", ["sea", "dusk", "calm", "twilight"]),
    ("Amber Ridge", 1, "landscape", "Romantic", "Canvas", "Oil", ["#3b1f4a", "#f59e0b", "#b45309", "#7c2d12", "#451a03", "#fff3c4"], "Layered ridges glow amber as the last sunlight burns across a violet sky.", ["sunset", "mountains", "warm"]),
    ("Alpine Lake Morning", 6, "landscape", "Realist", "Paper", "Watercolor", ["#7fb4d8", "#e8f1f5", "#5f8aa3", "#2f6a52", "#1d4d3a", "#fff7d6"], "Morning mist lifts from an alpine lake framed by green slopes and pale peaks.", ["lake", "mist", "mountains", "morning"]),
    ("Violet Dusk Hills", 7, "landscape", "Symbolist", "Canvas", "Acrylic", ["#2a1450", "#d17ac4", "#7a3fa0", "#4b2379", "#2b1450", "#ffe3a8"], "Rolling hills dissolve into purple haze as the sky turns rose and gold.", ["dusk", "hills", "dreamlike"]),
    ("Sunlit Sunflowers", 3, "flower", "Post-Impressionist", "Canvas", "Oil", ["#3a2a12", "#f6c344", "#e8a317", "#4a2c0f", "#4f7a28", "#7a5a1e"], "Sunflowers lean toward a golden light, painted with thick, energetic strokes.", ["sunflowers", "summer", "warm"]),
    ("Cherry Blossom Branch", 5, "flower", "Impressionist", "Paper", "Watercolor", ["#3b1f3a", "#f7a8c4", "#ffd1e0", "#f2c14e", "#6b8f5e", "#f9d5e5"], "Pale pink blossoms drift across a dark plum ground in a delicate spring study.", ["blossom", "spring", "delicate"]),
    ("Red Poppies", 2, "flower", "Expressionist", "Canvas", "Acrylic", ["#20150f", "#d62828", "#e85d3a", "#1a1a1a", "#4f6b2a", "#7a3b2e"], "A burst of red poppies against a dark field, loose and full of movement.", ["poppies", "bold", "field"]),
    ("Violet Irises", 0, "flower", "Post-Impressionist", "Linen", "Oil", ["#1a1030", "#7a4fd0", "#b79af2", "#ffd54a", "#3f7a52", "#3a2a60"], "Irises in deep violet rise from green leaves against a twilight backdrop.", ["irises", "garden", "twilight"]),
    ("Forest Study", 6, "nature", "Naturalist", "Canvas", "Oil", ["#d4e8c2", "#a7c99a", "#4b5d3a", "#3b2a1a", "#2d6a4f", "#f4f1bb"], "Sunlight filters through tall trunks into a green woodland clearing.", ["forest", "trees", "sunlight"]),
    ("Misty Pines", 5, "nature", "Realist", "Paper", "Watercolor", ["#cfe3e0", "#e9f2f0", "#5d7f7c", "#294a4a", "#1f5c58", "#fff8e0"], "Cool teal mist hangs between dark pines on a quiet morning.", ["pines", "mist", "quiet"]),
    ("Autumn Grove", 3, "nature", "Impressionist", "Wood panel", "Oil", ["#f4d9a6", "#fbe7c0", "#7a4e2d", "#4a2c14", "#d9731f", "#fff1c9"], "A grove of trees burns orange in autumn light.", ["autumn", "trees", "warm"]),
    ("River Reeds", 1, "nature", "Naturalist", "Paper", "Gouache", ["#bfe0c0", "#e2f3e0", "#6a8f4e", "#375a2a", "#4f8a3a", "#fff9c9"], "Green reeds line a slow river under soft, hazy light.", ["river", "reeds", "calm"]),
    ("Cobalt Drift", 4, "abstract", "Modern Abstract", "Canvas", "Acrylic", ["#0a1a4a", "#2457d6", "#6ea8ff", "#c3d9ff", "#f2b544", "#ffffff"], "Overlapping cobalt and sky-blue shapes drift across the canvas with a single gold accent.", ["blue", "shapes", "modern"]),
    ("Soft Geometry", 2, "abstract", "Geometric Abstract", "Paper", "Gouache", ["#f6e6d8", "#e76f51", "#f4a261", "#2a9d8f", "#264653", "#fffaf0"], "Warm and cool geometric forms balance one another in a playful arrangement.", ["geometry", "warm", "playful"]),
    ("Crimson Static", 7, "abstract", "Abstract Expressionist", "Canvas", "Oil", ["#1b0a0f", "#b3122e", "#ff4d5a", "#ffb3b3", "#550c18", "#ffe6e6"], "Layered reds vibrate against deep shadow in an intense, emotional composition.", ["red", "intense", "energy"]),
    ("Emerald Fields", 4, "abstract", "Modern Abstract", "Canvas", "Acrylic", ["#052e22", "#10a06c", "#6ee7b7", "#d9f99d", "#065f46", "#ecfdf5"], "Emerald and lime planes suggest fields seen from far above.", ["green", "fields", "aerial"]),
    ("Lady in Rose", 0, "figurative", "Realist", "Canvas", "Oil", ["#7a4a4a", "#e8bfa0", "#3a2012", "#c2528a", "#f2c879", "#f7e3d3"], "A calm portrait of a woman in a rose-coloured gown against a warm wall.", ["portrait", "woman", "rose"]),
    ("The Reader", 3, "figurative", "Realist", "Linen", "Oil", ["#3b3024", "#d9a77f", "#2a1a10", "#4a6a5a", "#c98d5a", "#e8d7bd"], "A seated figure in earthy tones, absorbed in thought.", ["portrait", "reading", "earth tones"]),
    ("Blue Shawl", 5, "figurative", "Impressionist", "Canvas", "Oil", ["#2a3a52", "#e4b79a", "#1f1410", "#2f5aa8", "#9bbcf2", "#d6e2f5"], "A figure wrapped in a bright blue shawl, painted with soft, broken colour.", ["portrait", "shawl", "blue"]),
    ("Old Fisherman", 6, "figurative", "Realist", "Paper", "Pastel", ["#5a4a3a", "#c99572", "#d8d2c4", "#2f3b44", "#8a5a3a", "#e8dccb"], "A weathered fisherman rendered in muted pastel tones.", ["portrait", "fisherman", "muted"]),
    ("Golden Halo", 7, "religious", "Byzantine-inspired", "Wood panel", "Tempera", ["#2a1a05", "#8a5a12", "#7a1f1f", "#1f3a6b", "#f6c344", "#fff2b3"], "A solemn figure with a golden halo stands beneath an arch of warm light.", ["halo", "gold", "sacred"]),
    ("Nativity Light", 1, "religious", "Renaissance-inspired", "Canvas", "Oil", ["#0d1b3d", "#2c4a8a", "#a33a3a", "#2d5b9a", "#f4c95d", "#fff4c2"], "Soft golden light falls on a robed figure in a night-blue sanctuary.", ["nativity", "night", "light"]),
    ("Stained Glass Vigil", 2, "religious", "Gothic-inspired", "Canvas", "Acrylic", ["#1a0b2e", "#5a2a9c", "#c0392b", "#2c6fbb", "#f1c40f", "#ffe9a8"], "Jewel colours evoke stained glass around a figure in quiet vigil.", ["vigil", "stained glass", "jewel tones"]),
    ("Quiet Procession", 4, "religious", "Renaissance-inspired", "Linen", "Oil", ["#2a120c", "#7a3b1f", "#9e2a2b", "#3a5a7a", "#e0b13a", "#ffe6a8"], "Warm reds and browns surround a figure in a hushed, ceremonial scene.", ["procession", "ceremony", "warm"]),
]


class Command(BaseCommand):
    help = "Create categories, artists and generated sample artworks (idempotent). Use --demo-users for demo accounts and activity."

    def add_arguments(self, parser):
        parser.add_argument("--demo-users", action="store_true", help="Create admin/demo accounts and sample activity.")
        parser.add_argument("--regenerate", action="store_true", help="Regenerate artwork images even if they exist.")

    def handle(self, *args, **opts):
        cats = {}
        for order, (name, slug, desc) in enumerate(CATEGORIES):
            cats[slug], _ = Category.objects.update_or_create(slug=slug, defaults={"name": name, "description": desc, "sort_order": order})
        artists = []
        for name, country in ARTISTS:
            artist, _ = Artist.objects.get_or_create(name=name, defaults={
                "country": country, "biography": "Fictional artist created for the ArtMind sample catalogue."})
            artists.append(artist)
        created = 0
        for i, (title, ai, cat, style, surface, medium, pal, desc, tags) in enumerate(SPECS):
            art, is_new = Artwork.objects.get_or_create(title=title, defaults={
                "artist": artists[ai], "category": cats[cat], "style": style, "surface": surface,
                "medium": medium, "description": desc})
            if is_new or opts["regenerate"] or not art.image:
                img = art_generator.generate(cat, pal, seed=i * 7 + 3)
                fname = f"{slugify(title)}.jpg"
                if art.image.storage.exists(f"artworks/{fname}"):
                    art.image.storage.delete(f"artworks/{fname}")  # keep the seed re-runnable without duplicate files
                art.image.save(fname, ContentFile(art_generator.to_jpeg_bytes(img)), save=False)
                clusters = dominant_colors(img)
                art.dominant_colors = clusters
                art.color_family = family_from_clusters(clusters)
                art.save()
            for t in tags:
                art.tags.add(Tag.objects.get_or_create(name=t)[0])
            created += int(is_new)
        self.stdout.write(f"Artworks: {Artwork.objects.count()} ({created} new). Features: {ensure_features()} computed.")
        if opts["demo_users"]:
            self._demo()

    def _demo(self):
        User = get_user_model()
        needs_admin = not User.objects.filter(username="admin").exists()
        needs_demo = not User.objects.filter(username="demo").exists()
        required_passwords = []
        if needs_admin and not os.getenv("ARTMIND_ADMIN_PASSWORD"):
            required_passwords.append("ARTMIND_ADMIN_PASSWORD")
        if needs_demo and not os.getenv("ARTMIND_DEMO_USER_PASSWORD"):
            required_passwords.append("ARTMIND_DEMO_USER_PASSWORD")
        if required_passwords:
            names = ", ".join(required_passwords)
            raise CommandError(f"Set {names} locally in backend/.env before using --demo-users.")

        if needs_admin:
            User.objects.create_superuser("admin", "admin@artmind.local", os.environ["ARTMIND_ADMIN_PASSWORD"])
        demo, made = User.objects.get_or_create(username="demo", defaults={"email": "demo@artmind.local"})
        if made:
            demo.set_password(os.environ["ARTMIND_DEMO_USER_PASSWORD"])
            demo.save()
        profile = get_profile(demo)
        profile.preferred_categories.set(Category.objects.filter(slug__in=["landscape", "abstract"]))
        profile.bio = "Demo account with sample activity."
        profile.save()
        if UserActivity.objects.exists():
            self.stdout.write("Activity already present; skipping sample activity.")
            return
        rng = random.Random(42)
        arts = list(Artwork.objects.all())
        weights = [3 if a.category.slug in ("landscape", "abstract") else 1 for a in arts]
        now = timezone.now()
        for title in ("Blue Hour Coast", "Cobalt Drift"):
            Favourite.objects.get_or_create(user=demo, artwork=Artwork.objects.get(title=title))
        for _ in range(260):
            art = rng.choices(arts, weights)[0]
            when = now - timedelta(days=rng.random() * 14, hours=rng.random() * 12)
            owner = demo if rng.random() < 0.18 else None
            act = UserActivity.objects.create(user=owner, artwork=art, action="view")
            UserActivity.objects.filter(pk=act.pk).update(created_at=when)
            Artwork.objects.filter(pk=art.pk).update(view_count=art.view_count + 1)
            art.view_count += 1
            if owner:
                hist = ViewingHistory.objects.create(user=demo, artwork=art)
                ViewingHistory.objects.filter(pk=hist.pk).update(viewed_at=when)
        self.stdout.write("Optional demo users and sample activity created. Credentials are set by local environment variables.")
