from django.urls import path

from . import views

urlpatterns = [
    path("", views.recommended),
    path("similar/<int:pk>/", views.similar),
    path("popular/", views.popular),
    path("trending/", views.trending),
    path("collections/", views.collections),
]
