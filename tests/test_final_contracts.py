from io import StringIO

from rest_framework.test import APIClient

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.auths.models import User
from apps.events.models import Event
from apps.venues.models import Venue
from tests.utils import require_isolated_services


@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class FinalContractTests(TestCase):
    def setUp(self):
        require_isolated_services()
        call_command("seed", stdout=StringIO())
        self.client = APIClient()
        self.owner = User.objects.get(email="owner@example.com")
        self.reader = User.objects.get(email="reader@example.com")
        self.venue = Venue.objects.get(name_en="Community hall")
        self.future = Event.objects.get(title_en="Django workshop")
        self.past = Event.objects.get(title_en="Python meetup")
        cache.clear()

    def test_collection_pagination_is_bounded_and_exposes_metadata(self):
        response = self.client.get("/api/venues/v1/venues?page_size=1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(response.data["page_size"], 1)
        self.assertEqual(response.data["total_pages"], 2)
        self.assertIn("page=2", response.data["next"])

    def test_invalid_filters_return_field_errors(self):
        for query in [
            "venue=abc",
            "status=INVALID",
            "starts_after=not-a-date",
            "page_size=abc",
            "page_size=0",
            "page_size=101",
            "page=0",
            "unexpected=1",
            "venue=1&venue=2",
        ]:
            with self.subTest(query=query):
                response = self.client.get("/api/events/v1/events?" + query)
                self.assertEqual(response.status_code, 400, response.data)

    def test_drf_json_format_override_remains_compatible(self):
        response = self.client.get("/api/events/v1/events?format=json&topic=web")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.data["count"], 1)

    def test_pagination_rejects_decimal_integer_spellings(self):
        for query in ["page=1.0", "page_size=1.0"]:
            with self.subTest(query=query):
                response = self.client.get("/api/events/v1/events?" + query)
                self.assertEqual(response.status_code, 400, response.data)

    def test_new_query_errors_follow_anonymous_language(self):
        for language, expected in [
            ("en", "Unknown query parameter."),
            ("ru", "Неизвестный параметр запроса."),
            ("kk", "Сұраудың белгісіз параметрі."),
        ]:
            with self.subTest(language=language):
                response = self.client.get(
                    "/api/events/v1/events?unexpected=1", HTTP_ACCEPT_LANGUAGE=language
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(str(response.data["unexpected"][0]), expected)

    def test_filters_search_translations_and_validate_date_order(self):
        response = self.client.get("/api/events/v1/events?search=Практикум&status=PUBLISHED")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([r["id"] for r in response.data["results"]], [self.future.pk])
        response = self.client.get(
            "/api/events/v1/events?starts_after=2030-01-01T00:00:00Z"
            "&starts_before=2020-01-01T00:00:00Z"
        )
        self.assertEqual(response.status_code, 400)

    def test_venue_filters_cannot_reveal_hidden_rows(self):
        Venue.objects.create(
            owner=self.owner,
            name_en="Hidden",
            name_ru="Скрытая",
            name_kk="Жасырын",
            description_en="Private",
            description_ru="Закрытая",
            description_kk="Жеке",
            address="Local demo",
            capacity=10,
            is_active=False,
        )
        response = self.client.get("/api/venues/v1/venues?is_active=false")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/venues/v1/venues?is_active=false")
        self.assertEqual(response.data["count"], 1)

    def test_private_collections_are_filtered_after_visibility(self):
        self.client.force_authenticate(self.reader)
        response = self.client.get(f"/api/bookings/v1/bookings?event={self.past.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["event"], self.past.pk)
        response = self.client.get("/api/reviews/v1/reviews?min_rating=5&max_rating=5")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            self.client.get("/api/reviews/v1/reviews?min_rating=5&max_rating=2").status_code, 400
        )

    def test_staff_user_list_has_filters_and_the_same_paginator(self):
        staff = User.objects.create_superuser(
            "staff@example.com", None, first_name="Local", last_name="Staff"
        )
        self.client.force_authenticate(staff)
        response = self.client.get("/api/auths/v1/users?search=owner&page_size=1")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.data, dict)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.owner.pk)
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get("/api/auths/v1/users?search=owner").status_code, 403)

    def test_nested_read_data_is_safe_and_foreign_keys_remain_compatible(self):
        response = self.client.get(f"/api/events/v1/events/{self.future.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["venue"], self.venue.pk)
        self.assertIn("venue_detail", response.data)
        self.assertEqual(response.data["venue_detail"]["name"], "Community hall")
        self.assertEqual(response.data["organizer_detail"]["id"], self.owner.pk)
        self.assertNotIn("email", response.data["organizer_detail"])
        self.assertNotIn("password", response.data["organizer_detail"])
        self.client.force_authenticate(self.reader)
        response = self.client.get("/api/bookings/v1/bookings")
        self.assertIn("event_detail", response.data["results"][0])
        self.assertNotIn("email", response.data["results"][0]["user_detail"])

    def test_input_serializer_cannot_assign_owner_or_profile_roles(self):
        self.client.force_authenticate(self.reader)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/venues/v1/venues",
                {
                    "name_en": "New room",
                    "name_ru": "Новый зал",
                    "name_kk": "Жаңа зал",
                    "description_en": "Local",
                    "description_ru": "Учебный",
                    "description_kk": "Оқу",
                    "address": "Local only",
                    "capacity": 12,
                    "owner": self.owner.pk,
                },
                format="json",
            )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["owner"], self.reader.pk)
        self.assertIn("owner_detail", response.data)
        self.assertEqual(response.data["owner_detail"]["id"], self.reader.pk)
        response = self.client.patch(
            "/api/auths/v1/users/me",
            {"first_name": "Updated", "is_staff": True, "email": "different@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.reader.refresh_from_db()
        self.assertFalse(self.reader.is_staff)
        self.assertEqual(self.reader.email, "reader@example.com")
