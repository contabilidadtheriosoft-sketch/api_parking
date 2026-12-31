from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("company/", include("company.urls")),
    path("vehicle/", include("vehicle.urls")),
    path("parkingsession/", include("parkingsession.urls")),
    path("employee/", include("employee.urls")),
    path("cashclosure/", include("cashclosure.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)