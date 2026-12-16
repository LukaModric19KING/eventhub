from datetime import timedelta
from io import StringIO

from rest_framework.exceptions import NotFound
from rest_framework.test import APIClient

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import Event
from apps.events.services import save_topic
from apps.reviews.models import Review
from tests.utils import require_isolated_services


@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class FinalDiscoveryTests(TestCase):
    def setUp(self):
        require_isolated_services()
        call_command("seed", stdout=StringIO())
        cache.clear()
        self.client = APIClient()
        self.owner = User.objects.get(email="owner@example.com")
        self.reader = User.objects.get(email="reader@example.com")
        self.staff = User.objects.create_superuser(
            "local-staff@example.com",
            None,
            first_name="Local",
            last_name="Staff",
            email_verified_at=timezone.now(),
        )
        self.future = Event.objects.get(title_en="Django workshop")
        self.past = Event.objects.get(title_en="Python meetup")
        self.draft = Event.objects.get(title_en="Planning session")

    def topic(self) -> dict:
        self.client.force_authenticate(self.staff)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/events/v1/topics",
                {"slug": "science", "name_en": "Science", "name_ru": "Наука", "name_kk": "Ғылым"},
                format="json",
            )
        self.assertEqual(response.status_code, 201, getattr(response, "data", None))
        return response.data

    def test_topic_crud_is_public_read_and_staff_write(self):
        topic = self.topic()
        path = f"/api/events/v1/topics/{topic['id']}"
        self.client.force_authenticate(None)
        response = self.client.get(path, HTTP_ACCEPT_LANGUAGE="ru")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Наука")
        self.assertNotIn("name_en", response.data)
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.patch(path, {"name_en": "Other"}).status_code, 403)
        self.client.force_authenticate(self.staff)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.client.patch(path, {"name_ru": "Научные встречи"}).status_code, 200
            )
        self.client.force_authenticate(None)
        response = self.client.get(
            "/api/events/v1/topics?search=Научные", HTTP_ACCEPT_LANGUAGE="ru"
        )
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Научные встречи")
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.delete(path).status_code, 204)

    def test_topics_validate_translations_and_unique_slug(self):
        self.topic()
        for payload in [
            {"slug": "missing", "name_en": "Missing"},
            {"slug": "science", "name_en": "Science", "name_ru": "Наука", "name_kk": "Ғылым"},
            {"slug": "empty", "name_en": "", "name_ru": "Тема", "name_kk": "Тақырып"},
        ]:
            with self.subTest(payload=payload):
                self.assertEqual(
                    self.client.post("/api/events/v1/topics", payload).status_code, 400
                )

    def test_topic_removed_before_locked_update_returns_not_found(self):
        from apps.events.models import Topic

        topic = Topic.objects.get(pk=self.topic()["id"])
        Topic.objects.filter(pk=topic.pk).delete()
        with self.assertRaises(NotFound):
            save_topic(self.staff, {"name_en": "Updated"}, instance=topic)

    def test_draft_topics_are_nested_and_cannot_be_deleted_while_referenced(self):
        topic = self.topic()
        path = f"/api/events/v1/events/{self.draft.pk}"
        self.client.force_authenticate(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(path, {"topics": [topic["id"]]}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([t["id"] for t in response.data["topics"]], [topic["id"]])
        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.delete(f"/api/events/v1/topics/{topic['id']}").status_code, 409
        )
        self.client.force_authenticate(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.client.patch(path, {"topics": []}, format="json").status_code, 200
            )
        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.delete(f"/api/events/v1/topics/{topic['id']}").status_code, 204
        )

    def test_topic_ids_are_validated_and_published_events_stay_immutable(self):
        topic = self.topic()
        self.client.force_authenticate(self.owner)
        self.assertEqual(
            self.client.patch(
                f"/api/events/v1/events/{self.draft.pk}", {"topics": [999999]}, format="json"
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/events/v1/events/{self.future.pk}", {"topics": [topic["id"]]}, format="json"
            ).status_code,
            409,
        )
        self.client.force_authenticate(self.reader)
        self.assertEqual(
            self.client.patch(
                f"/api/events/v1/events/{self.draft.pk}", {"topics": [topic["id"]]}, format="json"
            ).status_code,
            404,
        )

    def test_public_discovery_filters_topics_without_revealing_drafts(self):
        response = self.client.get(
            "/api/events/v1/events?topic=web&status=PUBLISHED&min_available=18"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([r["id"] for r in response.data["results"]], [self.future.pk])
        self.assertEqual(response.data["results"][0]["available_seats"], 18)
        self.assertEqual(len(response.data["results"][0]["topics"]), 2)
        self.assertEqual(self.client.get("/api/events/v1/events?topic=unknown").data["count"], 0)
        self.assertEqual(self.client.get("/api/events/v1/events?status=DRAFT").data["count"], 0)
        self.assertEqual(self.client.get("/api/events/v1/events?min_available=-1").status_code, 400)
        self.assertEqual(
            self.client.get("/api/events/v1/events?ordering=untrusted").status_code, 400
        )

    def test_annotations_do_not_multiply_bookings_or_reviews(self):
        Booking.objects.create(
            user=self.owner,
            event=self.past,
            quantity=1,
            status=Booking.Status.CONFIRMED,
            expires_at=timezone.now() - timedelta(days=1),
        )
        Review.objects.create(
            author=self.owner,
            event=self.past,
            rating=1,
            body_en="Needs work",
            body_ru="Нужна доработка",
            body_kk="Жетілдіру керек",
        )
        response = self.client.get(f"/api/events/v1/events/{self.past.pk}")
        self.assertIn("reviews_count", response.data)
        self.assertEqual(response.data["reviews_count"], 2)
        self.assertEqual(response.data["average_rating"], 3.0)
        self.assertEqual(response.data["reserved_seats"], 2)
        self.assertEqual(response.data["available_seats"], 0)
        future = self.client.get(f"/api/events/v1/events/{self.future.pk}").data
        self.assertEqual(future["reserved_seats"], 2)
        self.assertEqual(future["reviews_count"], 0)
        self.assertIsNone(future["average_rating"])

    def test_public_availability_recomputes_after_a_hold_expires(self):
        first = self.client.get("/api/events/v1/events?status=PUBLISHED")
        self.assertEqual(first.status_code, 200)
        self.assertIn("available_seats", first.data["results"][0])
        self.assertEqual(first.data["results"][0]["available_seats"], 18)
        Booking.objects.filter(event=self.future).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        second = self.client.get("/api/events/v1/events?status=PUBLISHED")
        self.assertEqual(second.data["results"][0]["available_seats"], 20)

    def test_nested_topics_and_locale_have_constant_sql_budget(self):
        self.topic()
        self.client.force_authenticate(None)
        with self.assertNumQueries(3):
            small = self.client.get("/api/events/v1/events?page_size=1", HTTP_ACCEPT_LANGUAGE="ru")
        self.assertEqual(small.status_code, 200)
        self.assertEqual(len(small.data["results"]), 1)
        for index in range(8):
            event = Event.objects.create(
                organizer=self.owner,
                venue=self.future.venue,
                title_en=f"Extra {index}",
                title_ru=f"Дополнение {index}",
                title_kk=f"Қосымша {index}",
                description_en="Local",
                description_ru="Учебный",
                description_kk="Оқу",
                starts_at=self.future.starts_at,
                ends_at=self.future.ends_at,
                capacity=10,
                status=Event.Status.PUBLISHED,
            )
            event.topics.set(self.future.topics.all())
        with self.assertNumQueries(3):
            large = self.client.get(
                "/api/events/v1/events?page_size=100", HTTP_ACCEPT_LANGUAGE="ru"
            )
        self.assertEqual(len(large.data["results"]), 10)
        self.assertEqual(large["Content-Language"], "ru")
        self.assertIn("topics", large.data["results"][0])

    def test_seed_covers_topics_and_is_idempotent(self):
        response = self.client.get("/api/events/v1/topics")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        before = list(self.future.topics.values_list("slug", flat=True))
        call_command("seed", stdout=StringIO())
        self.assertEqual(self.client.get("/api/events/v1/topics").data["count"], 3)
        self.assertEqual(list(self.future.topics.values_list("slug", flat=True)), before)
