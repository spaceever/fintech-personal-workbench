import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0002_seed_members_and_roles"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=30, unique=True, verbose_name="项目编号")),
                ("category", models.CharField(choices=[("AI报告", "AI报告"), ("AI多模态", "AI多模态"), ("AI知识库", "AI知识库"), ("AI问数", "AI问数"), ("AI审核", "AI审核"), ("其他类", "其他类")], max_length=20, verbose_name="AI需求类别")),
                ("scenario", models.CharField(max_length=200, verbose_name="使用场景")),
                ("requirement_detail", models.TextField(verbose_name="具体需求")),
                ("requirement_department", models.CharField(max_length=100, verbose_name="需求部门")),
                ("priority", models.CharField(choices=[("高", "高"), ("中", "中"), ("低", "低")], max_length=10, verbose_name="优先级")),
                ("followers", models.CharField(blank=True, max_length=200, verbose_name="跟进人")),
                ("status", models.CharField(choices=[("已上线", "已上线"), ("进行中", "进行中"), ("开发中", "开发中"), ("待跟进", "待跟进"), ("待取消", "待取消"), ("已取消", "已取消")], max_length=20, verbose_name="状态")),
                ("stage", models.CharField(blank=True, max_length=100, verbose_name="当前阶段")),
                ("planned_completion_date", models.DateField(blank=True, null=True, verbose_name="计划完成日期")),
                ("objective_deliverables", models.TextField(blank=True, verbose_name="目标及交付物")),
                ("is_key_project", models.BooleanField(default=False, verbose_name="重点项目")),
                ("version", models.PositiveIntegerField(default=1, verbose_name="数据版本")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_projects", to=settings.AUTH_USER_MODEL, verbose_name="创建人")),
                ("owner", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="owned_projects", to="accounts.teammember", verbose_name="负责人")),
            ],
            options={"verbose_name": "项目", "verbose_name_plural": "项目", "ordering": ["code"]},
        ),
    ]
