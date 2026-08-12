from django.urls import path

from . import views


app_name = "projects"

urlpatterns = [
    path("", views.project_list, name="list"),
    path("import/", views.project_import, name="import"),
    path("import/commit/", views.project_import_commit, name="import_commit"),
    path("import/results/<int:pk>/", views.project_import_result, name="import_result"),
    path("export/", views.project_export, name="export"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/new/", views.category_edit, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_edit, name="category_edit"),
    path("new/", views.project_create, name="create"),
    path("<int:pk>/", views.project_detail, name="detail"),
    path("<int:pk>/quick-update/", views.project_quick_update, name="quick_update"),
    path("<int:pk>/delete/", views.project_delete, name="delete"),
    path("<int:pk>/edit/", views.project_edit, name="edit"),
]
