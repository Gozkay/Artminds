from django.urls import path

from . import views

urlpatterns = [
    path("artworks/", views.ArtworkListView.as_view()),
    path("categories/", views.category_list),
    path("filters/", views.filter_options),
]
