from django.contrib import admin
from django.urls import include, path

# Use namespace to keep URL reversing consistent across templates/views.
urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include(("labs.urls", "labs"), namespace="labs")),
]
