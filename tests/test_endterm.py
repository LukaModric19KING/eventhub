from datetime import timedelta
from io import StringIO

from rest_framework.test import APIClient

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import Event
from apps.reviews.models import Review
from apps.venues.models import Venue, VenueClosure
from tests.utils import require_isolated_services


@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class WorkflowTests(TestCase):
    def setUp(self):
        require_isolated_services()
        from django.core.cache import cache

        from apps.security import redis_client

        client = redis_client()
        for key in client.scan_iter(match="eventhub:rate:*"):
            client.delete(key)
        for key in cache._cache.get_client().scan_iter(match="eventhub-tests:*"):
            cache._cache.get_client().delete(key)
        call_command("seed", stdout=StringIO())
        self.client = APIClient()
        self.owner = User.objects.get(email="owner@example.com")
        self.reader = User.objects.get(email="reader@example.com")
        self.other = User.objects.get(email="unverified@example.com")
        self.future = Event.objects.get(title_en="Django workshop")
        self.past = Event.objects.get(title_en="Python meetup")
        self.venue = Venue.objects.first()

    def auth(self, user):
        self.client.force_authenticate(user)

    def test_public_private_permissions_and_no_escalation(self):
        self.assertEqual(self.client.get("/api/events/v1/events").status_code, 200)
        self.assertEqual(self.client.get("/api/bookings/v1/bookings").status_code, 401)
        self.auth(self.reader)
        self.assertEqual(
            self.client.patch(
                f"/api/venues/v1/venues/{self.venue.pk}", {"capacity": 200}
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get(f"/api/auths/v1/users/{self.owner.pk}").status_code, 404)
        response = self.client.patch(
            "/api/auths/v1/users/me",
            {
                "is_staff": True,
                "email_verified_at": timezone.now().isoformat(),
                "preferred_language": "RU",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.reader.refresh_from_db()
        self.assertFalse(self.reader.is_staff)
        self.assertEqual(self.reader.preferred_language, "RU")
        self.auth(self.other)
        self.assertEqual(
            self.client.post(
                "/api/bookings/v1/bookings", {"event": self.future.pk, "quantity": 1}
            ).status_code,
            403,
        )
        for path in ["/api/events/v1/events/abc", "/api/venues/v1/venues/99999999999999999999999"]:
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_booking_capacity_confirm_cancel_and_expiry(self):
        self.auth(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/bookings/v1/bookings", {"event": self.future.pk, "quantity": 18}
            )
        self.assertEqual(response.status_code, 201, response.data)
        booking_id = response.data["id"]
        self.auth(self.reader)
        existing = Booking.objects.get(user=self.reader, event=self.future)
        self.assertEqual(
            self.client.patch(
                f"/api/bookings/v1/bookings/{existing.pk}", {"quantity": 3}
            ).status_code,
            409,
        )
        self.auth(self.owner)
        self.assertEqual(
            self.client.post(f"/api/bookings/v1/bookings/{booking_id}/confirm").status_code, 200
        )
        self.assertEqual(
            self.client.patch(
                f"/api/bookings/v1/bookings/{booking_id}", {"quantity": 1}
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.delete(f"/api/bookings/v1/bookings/{booking_id}").status_code, 409
        )
        self.assertEqual(
            self.client.post(f"/api/bookings/v1/bookings/{booking_id}/cancel").status_code, 200
        )
        self.assertEqual(
            self.client.delete(f"/api/bookings/v1/bookings/{booking_id}").status_code, 204
        )
        Booking.objects.filter(pk=existing.pk).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.auth(self.reader)
        self.assertEqual(
            self.client.post(f"/api/bookings/v1/bookings/{existing.pk}/confirm").status_code, 409
        )

    def test_closures_publish_cancel_and_protected_deletion(self):
        self.auth(self.owner)
        draft = Event.objects.get(status="DRAFT")
        self.assertEqual(
            self.client.post(f"/api/events/v1/events/{draft.pk}/publish").status_code, 200
        )
        closure = {
            "venue": self.venue.pk,
            "starts_at": self.future.starts_at.isoformat(),
            "ends_at": self.future.ends_at.isoformat(),
            "reason_en": "Repair",
            "reason_ru": "Ремонт",
            "reason_kk": "Жөндеу",
        }
        self.assertEqual(self.client.post("/api/venues/v1/closures", closure).status_code, 400)
        self.assertEqual(
            self.client.patch(
                f"/api/venues/v1/venues/{self.venue.pk}", {"capacity": 1}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.delete(f"/api/events/v1/events/{self.future.pk}").status_code, 409
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.client.post(f"/api/events/v1/events/{self.future.pk}/cancel").status_code, 200
            )
        self.assertFalse(
            Booking.objects.filter(event=self.future, status__in=["PENDING", "CONFIRMED"]).exists()
        )
        self.assertEqual(self.client.post("/api/venues/v1/closures", closure).status_code, 201)

    def test_review_eligibility_update_summary_and_delete(self):
        self.auth(self.owner)
        payload = {
            "event": self.past.pk,
            "rating": 2,
            "body_en": "Useful",
            "body_ru": "Полезно",
            "body_kk": "Пайдалы",
        }
        self.assertEqual(self.client.post("/api/reviews/v1/reviews", payload).status_code, 403)
        self.auth(self.reader)
        self.assertEqual(self.client.post("/api/reviews/v1/reviews", payload).status_code, 400)
        review = Review.objects.get(author=self.reader, event=self.past)
        self.assertEqual(
            self.client.patch(f"/api/reviews/v1/reviews/{review.pk}", {"rating": 0}).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(f"/api/reviews/v1/reviews/{review.pk}", {"rating": 4}).status_code,
            200,
        )
        summary = self.client.get(f"/api/events/v1/events/{self.past.pk}/ratings")
        self.assertEqual(summary.data, {"average": 4.0, "count": 1})
        self.assertEqual(
            self.client.delete(f"/api/reviews/v1/reviews/{review.pk}").status_code, 204
        )

    def test_business_data_localization_and_jwt_preference(self):
        for language, title in [
            ("EN", "Django workshop"),
            ("RU", "Практикум Django"),
            ("KZ", "Django тәжірибелік сабағы"),
        ]:
            self.auth(self.reader)
            self.client.patch("/api/auths/v1/users/me", {"preferred_language": language})
            response = self.client.get(f"/api/events/v1/events/{self.future.pk}")
            # force_authenticate bypasses JWT; anonymous headers exercise middleware.
            self.client.force_authenticate(None)
            response = self.client.get(
                f"/api/events/v1/events/{self.future.pk}",
                HTTP_ACCEPT_LANGUAGE={"EN": "en", "RU": "ru", "KZ": "kk"}[language],
            )
            self.assertEqual(response.data["title"], title)
        login = self.client.post(
            "/api/auths/v1/users/login",
            {"email": "reader@example.com", "password": "Local-EventHub-Only-47!"},
        )
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + login["X-Access-Token"])
        response = self.client.get(
            f"/api/events/v1/events/{self.future.pk}", HTTP_ACCEPT_LANGUAGE="en"
        )
        self.assertEqual(response.data["title"], "Django тәжірибелік сабағы")
        self.assertEqual(response["Content-Language"], "kk")
        self.client.credentials()
        self.assertEqual(
            self.client.get(f"/api/events/v1/events/{self.future.pk}").data["title"],
            "Django workshop",
        )

    def test_crud_for_every_concrete_model_and_staff_moderation(self):
        # Each successful deletion uses new, unreferenced demo rows.
        self.auth(self.owner)
        venue_data = {
            "name_en": "New hall",
            "name_ru": "Новый зал",
            "name_kk": "Жаңа зал",
            "description_en": "Demo",
            "description_ru": "Пример",
            "description_kk": "Үлгі",
            "address": "Demo 10",
            "capacity": 30,
        }
        response = self.client.post("/api/venues/v1/venues", venue_data)
        self.assertEqual(response.status_code, 201, response.data)
        venue_id = response.data["id"]
        self.assertEqual(response.data["owner"], self.owner.pk)
        self.assertEqual(
            self.client.patch(f"/api/venues/v1/venues/{venue_id}", {"capacity": 40}).status_code,
            200,
        )
        now = timezone.now()
        closure = {
            "venue": venue_id,
            "starts_at": (now + timedelta(days=10)).isoformat(),
            "ends_at": (now + timedelta(days=11)).isoformat(),
            "reason_en": "Repair",
            "reason_ru": "Ремонт",
            "reason_kk": "Жөндеу",
        }
        response = self.client.post("/api/venues/v1/closures", closure)
        self.assertEqual(response.status_code, 201, response.data)
        closure_id = response.data["id"]
        self.assertEqual(
            self.client.patch(
                f"/api/venues/v1/closures/{closure_id}", {"reason_en": "Scheduled repair"}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.delete(f"/api/venues/v1/closures/{closure_id}").status_code, 204
        )
        event = {
            "venue": venue_id,
            "title_en": "New event",
            "title_ru": "Новое мероприятие",
            "title_kk": "Жаңа іс-шара",
            "description_en": "Demo",
            "description_ru": "Пример",
            "description_kk": "Үлгі",
            "starts_at": (now + timedelta(days=5)).isoformat(),
            "ends_at": (now + timedelta(days=5, hours=2)).isoformat(),
            "capacity": 20,
        }
        response = self.client.post("/api/events/v1/events", event)
        self.assertEqual(response.status_code, 201, response.data)
        event_id = response.data["id"]
        self.assertEqual(
            self.client.patch(f"/api/events/v1/events/{event_id}", {"capacity": 15}).status_code,
            200,
        )
        self.assertEqual(self.client.delete(f"/api/events/v1/events/{event_id}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/venues/v1/venues/{venue_id}").status_code, 204)
        staff = User.objects.create_user(
            "staff@example.com",
            "Strong-local-947!",
            first_name="Demo",
            last_name="Staff",
            is_staff=True,
            email_verified_at=now,
        )
        self.auth(staff)
        response = self.client.post(
            "/api/auths/v1/users",
            {
                "email": "newperson@example.com",
                "password": "Strong-local-947!",
                "first_name": "New",
                "last_name": "Person",
            },
        )
        self.assertEqual(response.status_code, 201, response.data)
        user_id = response.data["id"]
        self.assertEqual(self.client.get("/api/auths/v1/users").status_code, 200)
        self.assertEqual(
            self.client.patch(
                f"/api/auths/v1/users/{user_id}", {"last_name": "Updated", "is_superuser": True}
            ).status_code,
            200,
        )
        self.assertFalse(User.objects.get(pk=user_id).is_superuser)
        self.assertEqual(self.client.delete(f"/api/auths/v1/users/{user_id}").status_code, 204)
        review = Review.objects.first()
        self.assertEqual(
            self.client.delete(f"/api/reviews/v1/reviews/{review.pk}").status_code, 204
        )

    def test_translated_validation_and_localized_status_labels(self):
        self.auth(self.owner)
        response = self.client.post(
            "/api/venues/v1/closures",
            {
                "venue": self.venue.pk,
                "starts_at": self.future.starts_at.isoformat(),
                "ends_at": self.future.ends_at.isoformat(),
                "reason_en": "Repair",
                "reason_ru": "Ремонт",
                "reason_kk": "Жөндеу",
            },
            HTTP_ACCEPT_LANGUAGE="ru",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Закрытие пересекается", str(response.data))
        response = self.client.get(
            f"/api/events/v1/events/{self.future.pk}", HTTP_ACCEPT_LANGUAGE="kk"
        )
        self.assertEqual(response.data["status_label"], "Жарияланды")

    def test_admin_status_action_uses_business_service(self):
        admin = User.objects.create_superuser(
            "administrator@example.com",
            "Strong-local-947!",
            first_name="Demo",
            last_name="Admin",
            email_verified_at=timezone.now(),
        )
        self.client.force_authenticate(None)
        self.client.force_login(admin)
        draft = Event.objects.get(status="DRAFT")
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/admin/events/event/",
                {"action": "publish_selected", "_selected_action": [draft.pk]},
            )
        self.assertEqual(response.status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.status, "PUBLISHED")

    def test_admin_cannot_delete_or_demote_last_superuser(self):
        admin = User.objects.create_superuser(
            "administrator@example.com", "Strong-local-947!", first_name="Demo", last_name="Admin"
        )
        self.client.force_authenticate(None)
        self.client.force_login(admin)
        response = self.client.post(f"/admin/auths/user/{admin.pk}/delete/", {"post": "yes"})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=admin.pk, is_superuser=True).exists())
        response = self.client.post(
            f"/admin/auths/user/{admin.pk}/change/",
            {
                "email": admin.email,
                "first_name": admin.first_name,
                "last_name": admin.last_name,
                "preferred_language": "EN",
                "is_active": "on",
                "is_staff": "on",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 200)
        admin.refresh_from_db()
        self.assertTrue(admin.is_superuser)

    def test_closure_editor_receives_all_translation_fields(self):
        self.auth(self.owner)
        closure = VenueClosure.objects.first()
        response = self.client.get(f"/api/venues/v1/closures/{closure.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reason_ru"], "Техническое обслуживание")
        self.assertEqual(response.data["reason_kk"], "Техникалық қызмет көрсету")

    def test_profile_delete_rejects_non_object_json(self):
        self.auth(self.other)
        for payload in [[], ["password"], "password", 123]:
            with self.subTest(payload=payload):
                response = self.client.delete(
                    f"/api/auths/v1/users/{self.other.pk}", data=payload, format="json"
                )
                self.assertEqual(response.status_code, 400)
