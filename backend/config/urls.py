from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("gallery.urls")),
    path("api/", include("artworks.urls")),
    path("api/", include("activity.urls")),
    path("api/recommendations/", include("recommendations.urls")),
    path("api/", include("assistant.urls")),
    path("api/recognition/", include("recognition.urls")),
    path("api/analytics/", include("analytics.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
