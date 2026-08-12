from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("workflow", "0004_personalnote"),
    ]

    operations = [
        migrations.CreateModel(
            name="PersonalCalendarItem",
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
                ("title", models.CharField(max_length=120, verbose_name="事项名称")),
                ("scheduled_date", models.DateField(verbose_name="事项日期")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="personal_calendar_items",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="事项所有者",
                    ),
                ),
            ],
            options={
                "verbose_name": "个人日历事项",
                "verbose_name_plural": "个人日历事项",
                "ordering": ["scheduled_date", "created_at", "pk"],
            },
        ),
    ]
