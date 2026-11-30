from django.urls import path

from . import views

urlpatterns = [
    path("favourites/", views.favourites_list),
    path("favourites/<int:pk>/", views.favourite_toggle),
    path("history/", views.history_list),
]
