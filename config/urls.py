from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/", include("accounts.urls")),
    path("chat/", include("chat.urls")),
    path("", include("pages.urls")),
]
