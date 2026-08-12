from django.conf import settings
from django.db import models


class TeamMember(models.Model):
    name = models.CharField("姓名", max_length=50, unique=True)
    role_label = models.CharField("角色说明", max_length=50, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="登录账号",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="team_member",
    )
    is_active = models.BooleanField("在岗", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "团队人员"
        verbose_name_plural = "团队人员"

    def __str__(self):
        return self.name
