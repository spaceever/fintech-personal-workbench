import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("projects", "0002_seed_projects"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="ProgressUpdate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("summary", models.TextField(verbose_name="进展内容")),
                ("progress_percent", models.PositiveSmallIntegerField(blank=True, null=True, verbose_name="完成比例")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="progress_updates", to="projects.project")),
            ],
            options={"verbose_name": "进展记录", "verbose_name_plural": "进展记录", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Milestone",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=200, verbose_name="里程碑")),
                ("planned_date", models.DateField(blank=True, null=True, verbose_name="计划日期")),
                ("status", models.CharField(choices=[("待开始", "待开始"), ("进行中", "进行中"), ("已完成", "已完成")], default="待开始", max_length=20, verbose_name="状态")),
                ("sort_order", models.PositiveIntegerField(default=0, verbose_name="排序号")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="milestones", to="projects.project")),
            ],
            options={"verbose_name": "里程碑", "verbose_name_plural": "里程碑", "ordering": ["sort_order", "planned_date", "id"]},
        ),
        migrations.CreateModel(
            name="RiskIssue",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("title", models.CharField(max_length=200, verbose_name="风险问题")),
                ("description", models.TextField(blank=True, verbose_name="情况说明")),
                ("level", models.PositiveSmallIntegerField(choices=[(3, "高"), (2, "中"), (1, "低")], verbose_name="等级")),
                ("mitigation", models.TextField(blank=True, verbose_name="应对措施")),
                ("planned_resolution_date", models.DateField(blank=True, null=True, verbose_name="计划解决日期")),
                ("status", models.CharField(choices=[("开放", "开放"), ("已关闭", "已关闭")], default="开放", max_length=20, verbose_name="状态")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="risk_issues", to="projects.project")),
            ],
            options={"verbose_name": "风险问题", "verbose_name_plural": "风险问题", "ordering": ["-level", "planned_resolution_date", "id"]},
        ),
    ]
