from django.contrib import admin

from .models import TeamMember


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ("name", "role_label", "user", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("name", "user__username")
