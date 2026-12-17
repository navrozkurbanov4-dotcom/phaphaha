from datetime import timedelta
from io import BytesIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from users.models import User

from .models import Choice, Poll, Vote


class PollTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.voter = User.objects.create_user("ali", "ali@test.uz", "x")
        self.voter2 = User.objects.create_user("vali", "vali@test.uz", "x")
        self.owner = User.objects.create_user("lola", "lola@test.uz", "x", role="organizer")
        self.owner2 = User.objects.create_user("nodir", "nodir@test.uz", "x", role="organizer")
        self.poll = self.make_poll("Qaysi sport turi?", days=3)
        self.football, self.chess = self.poll.choices.all()
        self.url = f"/api/polls/{self.poll.pk}/"

    def make_poll(self, title, days):
        poll = Poll.objects.create(
            owner=self.owner, title=title, ends_at=timezone.now() + timedelta(days=days)
        )
        Choice.objects.create(poll=poll, text="Futbol")
        Choice.objects.create(poll=poll, text="Shaxmat")
        return poll

    def vote(self, choice, poll=None):
        poll = poll or self.poll
        return self.client.post(f"/api/polls/{poll.pk}/vote/", {"choice": choice.pk})

    def test_organizer_creates_poll(self):
        data = {
            "title": "Ekskursiya qayerga?",
            "ends_at": (timezone.now() + timedelta(days=1)).isoformat(),
            "choices": [{"text": "Samarqand"}, {"text": "Buxoro"}],
        }
        self.client.force_authenticate(self.voter)
        self.assertEqual(self.client.post("/api/polls/", data, format="json").status_code, 403)
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/polls/", data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(len(response.data["choices"]), 2)
        data["choices"] = [{"text": "Faqat bitta"}]
        self.assertEqual(self.client.post("/api/polls/", data, format="json").status_code, 400)

    def test_one_vote_per_user(self):
        self.assertEqual(self.vote(self.chess).status_code, 401)
        self.client.force_authenticate(self.voter)
        self.assertEqual(self.vote(self.chess).status_code, 201)
        self.assertEqual(self.vote(self.football).status_code, 400)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(poll=self.poll, choice=self.football, user=self.voter)

    def test_cannot_vote_after_end_or_for_foreign_choice(self):
        old = self.make_poll("Eski so'rovnoma", days=-1)
        self.client.force_authenticate(self.voter)
        self.assertEqual(self.vote(old.choices.first(), old).status_code, 400)
        self.assertEqual(self.vote(old.choices.first()).status_code, 400)

    def test_results_visibility_and_percent(self):
        self.client.force_authenticate(self.voter)
        self.assertEqual(self.client.get(f"{self.url}results/").status_code, 403)
        self.vote(self.chess)
        Vote.objects.create(poll=self.poll, choice=self.chess, user=self.voter2)
        Vote.objects.create(poll=self.poll, choice=self.football, user=self.owner2)
        data = self.client.get(f"{self.url}results/").data
        self.assertEqual(data["total"], 3)
        self.assertEqual([row["percent"] for row in data["results"]], [33.3, 66.7])

    def test_choices_are_locked_after_first_vote(self):
        self.client.force_authenticate(self.owner)
        data = {"choices": [{"text": "A"}, {"text": "B"}]}
        self.assertEqual(self.client.patch(self.url, data, format="json").status_code, 200)
        Vote.objects.create(poll=self.poll, choice=self.poll.choices.first(), user=self.voter)
        self.assertEqual(self.client.patch(self.url, data, format="json").status_code, 400)

    def test_only_owner_edits(self):
        self.client.force_authenticate(self.owner2)
        response = self.client.patch(self.url, {"title": "Boshqa"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_filter_search_ordering(self):
        self.make_poll("Eski so'rovnoma", days=-1)
        Vote.objects.create(poll=self.poll, choice=self.chess, user=self.voter)
        url = "/api/polls/"
        self.assertEqual(self.client.get(url, {"is_open": "true"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"is_open": "false"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "sport"}).data["count"], 1)
        results = self.client.get(url, {"ordering": "-votes_count"}).data["results"]
        self.assertEqual(results[0]["votes_count"], 1)

    def test_export_csv(self):
        Vote.objects.create(poll=self.poll, choice=self.chess, user=self.voter)
        self.client.force_authenticate(self.voter)
        self.assertEqual(self.client.get(f"{self.url}export/").status_code, 403)
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"{self.url}export/")
        self.assertIn("natija_", response["Content-Disposition"])
        self.assertIn("Shaxmat,1,100.0", response.content.decode())

    def test_image_upload(self):
        buffer = BytesIO()
        Image.new("RGB", (10, 10), "blue").save(buffer, "PNG")
        image = SimpleUploadedFile("rasm.png", buffer.getvalue(), content_type="image/png")
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"{self.url}image/", {"image": image}, format="multipart")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("/media/polls/", response.data["image"])

    def test_user_sees_only_own_votes(self):
        Vote.objects.create(poll=self.poll, choice=self.chess, user=self.voter)
        self.client.force_authenticate(self.voter2)
        self.assertEqual(self.client.get("/api/votes/").data["count"], 0)

    def test_pagination(self):
        for number in range(11):
            self.make_poll(f"Savol {number}", days=1)
        data = self.client.get("/api/polls/").data
        self.assertEqual((data["count"], len(data["results"])), (12, 10))
