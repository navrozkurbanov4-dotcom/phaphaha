from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from config.demo import demo_user
from polls.models import Choice, Poll, Vote

POLLS = [
    ("Sinf sayohati qayerga bo'lsin?", ["Samarqand", "Buxoro", "Xiva", "Zomin"]),
    ("Qaysi dasturlash tilini o'rganmoqchisiz?", ["Python", "JavaScript", "C++", "Dart"]),
    ("Maktabda qaysi to'garak ochilsin?", ["Robototexnika", "Shaxmat", "Rasm", "Ingliz tili"]),
    ("Dars soat nechida boshlansin?", ["08:00", "08:30", "09:00"]),
    ("Qaysi sport musobaqasini o'tkazamiz?", ["Futbol", "Voleybol", "Stol tennisi"]),
]


class Command(BaseCommand):
    help = "Namunaviy so'rovnomalar va foydalanuvchilarni yaratadi"

    def handle(self, *args, **options):
        owner = demo_user("tashkilotchi", "organizer")
        voter = demo_user("qatnashchi", "voter")
        for index, (title, choices) in enumerate(POLLS):
            poll, created = Poll.objects.get_or_create(
                title=title,
                defaults={
                    "owner": owner,
                    "description": "Fikringiz biz uchun muhim.",
                    "ends_at": timezone.now() + timedelta(days=365),
                },
            )
            if created:
                options_list = [Choice.objects.create(poll=poll, text=text) for text in choices]
                if index < 2:
                    Vote.objects.create(poll=poll, choice=options_list[0], user=voter)
        self.stdout.write(self.style.SUCCESS("Namunaviy ma'lumotlar tayyor."))
