from django.urls import path

from . import views


app_name = "workflow"

urlpatterns = [
    path("notes/", views.personal_note_list, name="personal_notes"),
    path("notes/create/", views.personal_note_create, name="personal_note_create"),
    path("notes/<int:pk>/update/", views.personal_note_update, name="personal_note_update"),
    path("notes/<int:pk>/pin/", views.personal_note_toggle_pin, name="personal_note_toggle_pin"),
    path("notes/<int:pk>/delete/", views.personal_note_delete, name="personal_note_delete"),
    path("calendar-items/create/", views.personal_calendar_item_create, name="personal_calendar_item_create"),
    path("calendar-items/<int:pk>/update/", views.personal_calendar_item_update, name="personal_calendar_item_update"),
    path("calendar-items/<int:pk>/delete/", views.personal_calendar_item_delete, name="personal_calendar_item_delete"),
    path("todos/new/", views.todo_edit, name="todo_create"),
    path("todos/quick-create/", views.todo_quick_create, name="todo_quick_create"),
    path("todos/<int:pk>/edit/", views.todo_edit, name="todo_edit"),
    path(
        "todos/<int:pk>/quick-update/",
        views.todo_quick_update,
        name="todo_quick_update",
    ),
    path("todos/<int:pk>/complete/", views.todo_complete, name="todo_complete"),
    path("todos/<int:pk>/toggle/", views.todo_toggle, name="todo_toggle"),
    path("todos/<int:pk>/delete/", views.todo_delete, name="todo_delete"),
    path("risks/", views.risk_list, name="risk_list"),
    path("risks/new/", views.risk_manage, name="risk_manage_create"),
    path("risks/<int:pk>/edit/", views.risk_manage, name="risk_manage_edit"),
    path("changes/", views.change_request_list, name="change_list"),
    path("changes/<int:pk>/", views.change_request_detail, name="change_detail"),
    path(
        "projects/<int:project_id>/progress/new/",
        views.progress_create,
        name="progress_create",
    ),
    path(
        "projects/<int:project_id>/milestones/new/",
        views.milestone_create,
        name="milestone_create",
    ),
    path(
        "projects/<int:project_id>/risks/new/",
        views.risk_create,
        name="risk_create",
    ),
]
