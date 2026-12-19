from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("reports/", include("apps.reports.urls")),
    path("", include("apps.vehicles.urls")),
]

admin.site.site_header = "Carfolio Admin"
admin.site.site_title = "Carfolio"
admin.site.index_title = "Operations"
