from django.contrib import admin

from .models import Artist, Artwork, Category, Tag


@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    list_display = ("title", "artist", "category", "style", "medium", "surface", "color_family", "view_count")
    list_filter = ("category", "style", "medium", "surface", "color_family")
    search_fields = ("title", "artist__name", "description")
    filter_horizontal = ("tags",)


admin.site.register(Category)
admin.site.register(Tag)
admin.site.register(Artist)
