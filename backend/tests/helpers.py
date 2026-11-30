import io
import shutil
import tempfile

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from PIL import Image

from artworks.colors import family_from_clusters
from artworks.models import Artist, Artwork, Category, Tag
from recognition.services import dominant_colors

TMP_MEDIA = tempfile.mkdtemp(prefix="artmind-test-media-")


def png_bytes(color=(30, 80, 200), size=(128, 128), fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, fmt)
    return buf.getvalue()


def make_artwork(title, category, style, surface, medium, color, tags=(), artist=None, views=0):
    artist = artist or Artist.objects.get_or_create(name="Test Artist")[0]
    img = Image.new("RGB", (128, 160), color)
    art = Artwork(title=title, artist=artist, category=category, style=style, surface=surface, medium=medium,
                  description=f"{title} description. Second sentence.", view_count=views)
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    art.image.save(f"{title}.jpg", ContentFile(buf.getvalue()), save=False)
    clusters = dominant_colors(img)
    art.dominant_colors, art.color_family = clusters, family_from_clusters(clusters)
    art.save()
    for t in tags:
        art.tags.add(Tag.objects.get_or_create(name=t)[0])
    return art


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ArtTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.abstract = Category.objects.create(name="Abstract", slug="abstract")
        cls.landscape = Category.objects.create(name="Landscape", slug="landscape")
        cls.flower = Category.objects.create(name="Flower", slug="flower")
        cls.a1 = make_artwork("Cobalt Test", cls.abstract, "Modern Abstract", "Canvas", "Acrylic", (30, 80, 210), ["blue", "shapes"], views=5)
        cls.a2 = make_artwork("Blue Two", cls.abstract, "Modern Abstract", "Paper", "Gouache", (20, 60, 190), ["blue"], views=2)
        cls.a3 = make_artwork("Green Hills", cls.landscape, "Realist", "Paper", "Watercolor", (40, 160, 60), ["hills", "morning"], views=9)
        cls.a4 = make_artwork("Amber Ridge Test", cls.landscape, "Romantic", "Canvas", "Oil", (230, 140, 20), ["sunset"], views=1)
        cls.a5 = make_artwork("Pink Blossom", cls.flower, "Impressionist", "Paper", "Watercolor", (240, 150, 190), ["blossom"], views=3)

    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)
