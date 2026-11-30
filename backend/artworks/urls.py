from django.urls import path

from . import views

urlpatterns = [
    path("artworks/<int:pk>/", views.artwork_detail),
    path("artworks/<int:pk>/export/", views.artwork_export),
    path("artworks/<int:pk>/summary/", views.artwork_regenerate_summary),
]
