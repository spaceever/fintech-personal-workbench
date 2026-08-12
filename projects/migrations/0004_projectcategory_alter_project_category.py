from django.db import migrations, models


DEFAULT_CATEGORIES = [
    "AI报告",
    "AI多模态",
    "AI知识库",
    "AI问数",
    "AI审核",
    "其他类",
]


def seed_categories(apps, schema_editor):
    ProjectCategory = apps.get_model("projects", "ProjectCategory")
    Project = apps.get_model("projects", "Project")
    names = DEFAULT_CATEGORIES + list(
        Project.objects.order_by()
        .values_list("category", flat=True)
        .distinct()
    )
    for index, name in enumerate(dict.fromkeys(filter(None, names)), start=1):
        ProjectCategory.objects.get_or_create(
            name=name,
            defaults={"sort_order": index},
        )


class Migration(migrations.Migration):
    dependencies = [("projects", "0003_importbatch_importrow")]

    operations = [
        migrations.CreateModel(
            name="ProjectCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=50, unique=True, verbose_name="类别名称")),
                ("sort_order", models.PositiveIntegerField(default=0, verbose_name="排序号")),
                ("is_active", models.BooleanField(default=True, verbose_name="启用")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "项目类别",
                "verbose_name_plural": "项目类别",
                "ordering": ["sort_order", "id"],
            },
        ),
        migrations.AlterField(
            model_name="project",
            name="category",
            field=models.CharField(max_length=50, verbose_name="AI需求类别"),
        ),
        migrations.RunPython(seed_categories, migrations.RunPython.noop),
    ]
