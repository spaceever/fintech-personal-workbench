import django.core.serializers.json
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("workflow", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=50, verbose_name="操作")),
                ("object_type", models.CharField(max_length=50, verbose_name="对象类型")),
                ("object_id", models.CharField(max_length=100, verbose_name="对象标识")),
                ("changes", models.JSONField(blank=True, default=dict, encoder=django.core.serializers.json.DjangoJSONEncoder, verbose_name="变更快照")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="audit_logs", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "操作日志", "verbose_name_plural": "操作日志", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="ProjectChangeRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("proposed_changes", models.JSONField(encoder=django.core.serializers.json.DjangoJSONEncoder, verbose_name="拟变更内容")),
                ("reason", models.TextField(verbose_name="变更原因")),
                ("base_version", models.PositiveIntegerField(verbose_name="项目原版本")),
                ("status", models.CharField(choices=[("pending", "待审核"), ("approved", "已通过"), ("rejected", "已拒绝")], default="pending", max_length=20, verbose_name="审核状态")),
                ("review_comment", models.TextField(blank=True, verbose_name="审核意见")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="change_requests", to="projects.project")),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="project_change_requests", to=settings.AUTH_USER_MODEL)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_project_changes", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "项目变更申请", "verbose_name_plural": "项目变更申请", "ordering": ["-created_at"]},
        ),
    ]
