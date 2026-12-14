"""Main URL file. Each app's URLs will be included here."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.core.views import favicon

urlpatterns = [
    path("favicon.ico", favicon),
    path("django-admin/", admin.site.urls),
    path("dashboard/", include("apps.dashboard.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.training.urls")),
    path("", include("apps.staffing.urls")),
    path("", include("apps.services.urls")),
    path("", include("apps.placements.urls")),
    path("", include("apps.payments.urls")),
]

# Show uploaded files during development only.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
