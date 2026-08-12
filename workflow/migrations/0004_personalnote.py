from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("workflow", "0003_todoitem"),
    ]

    operations = [
        migrations.CreateModel(
            name="PersonalNote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content", models.TextField(verbose_name="笔记内容")),
                ("is_pinned", models.BooleanField(default=False, verbose_name="置顶")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="personal_notes", to=settings.AUTH_USER_MODEL, verbose_name="笔记所有者")),
            ],
            options={
                "verbose_name": "个人笔记",
                "verbose_name_plural": "个人笔记",
                "ordering": ["-is_pinned", "-updated_at", "-pk"],
            },
        ),
    ]
