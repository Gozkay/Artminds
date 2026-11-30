from rest_framework import serializers

from .models import Artist, Artwork, Category


def favourite_ids(request):
    """Set of artwork ids the current user has saved (cached per request)."""
    if request is None or not getattr(request, "user", None) or not request.user.is_authenticated:
        return set()
    if not hasattr(request, "_favourite_ids"):
        from activity.models import Favourite
        request._favourite_ids = set(
            Favourite.objects.filter(user=request.user).values_list("artwork_id", flat=True))
    return request._favourite_ids


class CategorySerializer(serializers.ModelSerializer):
    artwork_count = serializers.SerializerMethodField()
    cover_image = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "artwork_count", "cover_image"]

    def get_artwork_count(self, obj):
        return obj.artworks.count()

    def get_cover_image(self, obj):
        top = obj.artworks.order_by("-view_count", "id").first()
        request = self.context.get("request")
        if top and top.image:
            return request.build_absolute_uri(top.image.url) if request else top.image.url
        return None


class ArtistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artist
        fields = ["id", "name", "biography", "country"]


class ArtworkListSerializer(serializers.ModelSerializer):
    artist_id = serializers.IntegerField(source="artist.id", read_only=True)
    artist_name = serializers.CharField(source="artist.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    is_favourite = serializers.SerializerMethodField()

    class Meta:
        model = Artwork
        fields = [
            "id", "title", "image", "artist_id", "artist_name", "category_name", "category_slug",
            "style", "surface", "medium", "color_family", "dominant_colors", "tags",
            "view_count", "is_favourite",
        ]

    def get_is_favourite(self, obj):
        return obj.id in favourite_ids(self.context.get("request"))


class ArtworkDetailSerializer(ArtworkListSerializer):
    artist = ArtistSerializer(read_only=True)

    class Meta(ArtworkListSerializer.Meta):
        fields = ArtworkListSerializer.Meta.fields + ["description", "ai_summary", "ai_summary_source", "artist", "created_at"]
