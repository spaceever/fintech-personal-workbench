from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("code", "scenario", "requirement_department", "priority", "status")
    list_filter = ("category", "priority", "status")
    search_fields = ("code", "scenario", "requirement_department", "followers")
