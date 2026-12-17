from django.conf import settings
from django.db import models
from django.utils import timezone

from config.validators import validate_file_size


class PollQuerySet(models.QuerySet):
    def open(self):
        return self.filter(is_active=True, ends_at__gt=timezone.now())

    def with_votes(self):
        # Count ishlatilganda Meta.ordering hisobga olinmaydi, tartibni ochiq yozamiz
        return self.annotate(votes_count=models.Count("votes")).order_by("-created_at", "-id")


class Poll(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="polls",
        verbose_name="Tashkilotchi",
    )
    title = models.CharField("Savol", max_length=200)
    description = models.TextField("Tavsif", blank=True)
    image = models.ImageField(
        "Rasm", upload_to="polls/", blank=True, validators=[validate_file_size]
    )
    ends_at = models.DateTimeField("Tugash vaqti")
    is_active = models.BooleanField("Faol", default=True)
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)

    objects = PollQuerySet.as_manager()

    class Meta:
        verbose_name = "So'rovnoma"
        verbose_name_plural = "So'rovnomalar"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title

    @property
    def is_open(self) -> bool:
        return self.is_active and self.ends_at > timezone.now()


class Choice(models.Model):
    poll = models.ForeignKey(
        Poll, on_delete=models.CASCADE, related_name="choices", verbose_name="So'rovnoma"
    )
    text = models.CharField("Variant", max_length=200)

    class Meta:
        verbose_name = "Variant"
        verbose_name_plural = "Variantlar"
        ordering = ["id"]

    def __str__(self):
        return self.text


class Vote(models.Model):
    poll = models.ForeignKey(
        Poll, on_delete=models.CASCADE, related_name="votes", verbose_name="So'rovnoma"
    )
    choice = models.ForeignKey(
        Choice, on_delete=models.CASCADE, related_name="votes", verbose_name="Variant"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Qatnashchi",
    )
    created_at = models.DateTimeField("Vaqti", auto_now_add=True)

    class Meta:
        verbose_name = "Ovoz"
        verbose_name_plural = "Ovozlar"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["poll", "user"], name="one_vote_per_user")
        ]

    def __str__(self):
        return f"{self.poll}: ovoz #{self.pk}"
