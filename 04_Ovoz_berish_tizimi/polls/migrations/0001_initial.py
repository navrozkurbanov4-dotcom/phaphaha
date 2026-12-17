import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import config.validators


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Poll",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Savol")),
                ("description", models.TextField(blank=True, verbose_name="Tavsif")),
                ("image", models.ImageField(blank=True, upload_to="polls/", validators=[config.validators.validate_file_size], verbose_name="Rasm")),
                ("ends_at", models.DateTimeField(verbose_name="Tugash vaqti")),
                ("is_active", models.BooleanField(default=True, verbose_name="Faol")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan")),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="polls", to=settings.AUTH_USER_MODEL, verbose_name="Tashkilotchi")),
            ],
            options={"verbose_name": "So'rovnoma", "verbose_name_plural": "So'rovnomalar", "ordering": ["-created_at", "-id"]},
        ),
        migrations.CreateModel(
            name="Choice",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.CharField(max_length=200, verbose_name="Variant")),
                ("poll", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="choices", to="polls.poll", verbose_name="So'rovnoma")),
            ],
            options={"verbose_name": "Variant", "verbose_name_plural": "Variantlar", "ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="Vote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Vaqti")),
                ("choice", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="votes", to="polls.choice", verbose_name="Variant")),
                ("poll", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="votes", to="polls.poll", verbose_name="So'rovnoma")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="votes", to=settings.AUTH_USER_MODEL, verbose_name="Qatnashchi")),
            ],
            options={
                "verbose_name": "Ovoz",
                "verbose_name_plural": "Ovozlar",
                "ordering": ["-created_at", "-id"],
                "constraints": [models.UniqueConstraint(fields=("poll", "user"), name="one_vote_per_user")],
            },
        ),
    ]
