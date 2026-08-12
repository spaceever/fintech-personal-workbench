from django.contrib import admin
from django.urls import include, path

from accounts.security import LockedLoginView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", LockedLoginView.as_view(), name="login"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/", include("accounts.urls")),
    path("projects/", include("projects.urls")),
    path("workflow/", include("workflow.urls")),
    path("reports/", include("reports.urls")),
    path("", include("core.urls")),
]
