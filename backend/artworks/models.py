from django.db import models

SURFACES = ["Canvas", "Paper", "Wood panel", "Linen"]
MEDIUMS = ["Oil", "Watercolor", "Acrylic", "Gouache", "Pastel", "Tempera"]


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Artist(models.Model):
    name = models.CharField(max_length=120)
    biography = models.TextField(blank=True)
    country = models.CharField(max_length=80, blank=True)
    image = models.ImageField(upload_to="artists/", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Artwork(models.Model):
    title = models.CharField(max_length=200)
    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name="artworks")
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="artworks/")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="artworks")
    style = models.CharField(max_length=80, db_index=True)
    surface = models.CharField(max_length=40, db_index=True)
    medium = models.CharField(max_length=40, db_index=True)
    color_family = models.CharField(max_length=20, blank=True, db_index=True)
    dominant_colors = models.JSONField(default=list, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="artworks")
    ai_summary = models.TextField(blank=True)
    ai_summary_source = models.CharField(max_length=20, blank=True)  # "llm" | "template"
    view_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title
