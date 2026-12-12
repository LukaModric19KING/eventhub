import time
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace

from rest_framework.exceptions import NotAuthenticated, Throttled, ValidationError
from rest_framework.test import APIClient

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone, translation

from apps.auths.models import User
from apps.auths.tasks import remind_unverified_users, send_verification_email
from apps.bookings.models import Booking
from apps.bookings.tasks import expire_pending_bookings, notify_booking_status
from apps.common import Unavailable
from apps.events.models import Event
from apps.events.tasks import complete_finished_events, notify_event_change
from apps.i18n import invalidate_language, language_for
from apps.reviews.models import Review
from apps.reviews.tasks import notify_low_rating, send_review_digest
from apps.security import consume_verification, digest, issue_verification, rate_limit, redis_client
from apps.venues.models import VenueClosure
from apps.venues.tasks import notify_closure_created, remind_upcoming_closures
from tests.utils import require_isolated_services


@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class TaskSecurityTests(TestCase):
    def setUp(self):
        require_isolated_services()
        client = redis_client()
        for key in client.scan_iter(match="eventhub:rate:*"):
            client.delete(key)
        call_command("seed", stdout=StringIO())
        self.owner = User.objects.get(email="owner@example.com")
        self.reader = User.objects.get(email="reader@example.com")
        self.unverified = User.objects.get(email="unverified@example.com")
        self.event = Event.objects.get(title_en="Django workshop")
        self.booking = Booking.objects.get(event=self.event)
        self.closure = VenueClosure.objects.first()
        self.review = Review.objects.first()
        for user in [self.owner, self.reader, self.unverified]:
            invalidate_language(user.pk)

    def test_all_on_demand_tasks_send_meaningful_mail_and_handle_deleted_rows(self):
        send_verification_email.run(self.unverified.pk)
        self.assertIn("verification token", mail.outbox[-1].body)
        self.assertEqual(mail.outbox[-1].to, ["unverified@example.com"])
        notify_closure_created.run(self.closure.pk)
        self.assertIn("Maintenance", mail.outbox[-1].body)
        notify_event_change.run(self.event.pk, "PUBLISHED")
        self.assertIn("Django workshop", mail.outbox[-1].body)
        notify_booking_status.run(self.booking.pk, "PENDING")
        self.assertIn("seats: 2", mail.outbox[-1].body)
        self.review.rating = 2
        self.review.save()
        notify_low_rating.run(self.review.pk)
        self.assertIn("2/5", mail.outbox[-1].body)
        count = len(mail.outbox)
        send_verification_email.run(99999)
        notify_closure_created.run(99999)
        notify_event_change.run(99999, "CANCELLED")
        notify_booking_status.run(99999, "EXPIRED")
        notify_low_rating.run(99999)
        self.assertEqual(len(mail.outbox), count)

    def test_each_periodic_task_changes_only_eligible_rows_and_is_repeatable(self):
        User.objects.filter(pk=self.unverified.pk).update(
            created_at=timezone.now() - timedelta(days=2)
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(remind_unverified_users.run(), 1)
        self.assertEqual(remind_unverified_users.run(), 0)
        self.unverified.refresh_from_db()
        self.assertIsNotNone(self.unverified.verification_reminder_sent_at)
        VenueClosure.objects.filter(pk=self.closure.pk).update(
            starts_at=timezone.now() + timedelta(hours=2)
        )
        self.assertEqual(remind_upcoming_closures.run(), 1)
        self.assertEqual(remind_upcoming_closures.run(), 0)
        Booking.objects.filter(pk=self.booking.pk).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(expire_pending_bookings.run(), 1)
        self.assertEqual(expire_pending_bookings.run(), 0)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, "EXPIRED")
        Event.objects.filter(pk=self.event.pk).update(
            starts_at=timezone.now() - timedelta(hours=3),
            ends_at=timezone.now() - timedelta(hours=1),
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(complete_finished_events.run(), 1)
        self.assertEqual(complete_finished_events.run(), 0)
        self.assertEqual(send_review_digest.run(), 1)
        self.assertIn("average rating 5.0/5", mail.outbox[-1].body)
        self.assertEqual(send_review_digest.run(), 0)

    def test_verification_token_real_ttl_atomic_consumption_and_api(self):
        token = issue_verification(self.unverified.pk)
        key = "eventhub:verify:" + digest(token)
        self.assertGreater(redis_client().ttl(key), 890)
        client = APIClient()
        self.assertEqual(
            client.post("/api/auths/v1/users/verification-confirm", {"token": token}).status_code,
            200,
        )
        self.unverified.refresh_from_db()
        self.assertIsNotNone(self.unverified.email_verified_at)
        self.assertEqual(
            client.post("/api/auths/v1/users/verification-confirm", {"token": token}).status_code,
            400,
        )
        expired = issue_verification(self.reader.pk)
        redis_client().pexpire("eventhub:verify:" + digest(expired), 1)
        time.sleep(0.02)
        with self.assertRaises(ValidationError):
            consume_verification(expired)

    def test_rate_scopes_user_isolation_atomic_counts_and_failure_policy(self):
        request = SimpleNamespace(
            user=self.reader, META={"REMOTE_ADDR": "127.0.0.77", "HTTP_X_FORWARDED_FOR": "1.2.3.4"}
        )
        for scope, period in [("user", 60), ("ip", 1), ("user_or_ip", 60)]:

            def endpoint(view, request):
                return "allowed"

            endpoint.__qualname__ = "test_limit_" + scope
            limited = rate_limit(scope=scope, limit=2, period=period)(endpoint)
            self.assertEqual(limited(None, request), "allowed")
            self.assertEqual(limited(None, request), "allowed")
            with self.assertRaises(Throttled) as failure:
                limited(None, request)
            self.assertGreaterEqual(failure.exception.wait, 1)
            request.META["HTTP_X_FORWARDED_FOR"] = "9.9.9.9"
            with self.assertRaises(Throttled):
                limited(None, request)
        anonymous = SimpleNamespace(
            user=SimpleNamespace(is_authenticated=False), META={"REMOTE_ADDR": "127.0.0.78"}
        )
        with self.assertRaises(NotAuthenticated):
            rate_limit(scope="user", limit=1, period=60)(lambda self, req: None)(None, anonymous)
        with self.assertRaises(ValueError):
            rate_limit(scope="invalid", limit=1, period=1)

        @rate_limit(scope="user", limit=1, period=60)
        def isolated(view, request):
            return True

        self.assertTrue(isolated(None, request))
        request.user = self.owner
        self.assertTrue(isolated(None, request))
        with override_settings(SECURITY_REDIS_URL="redis://127.0.0.1:1/14"):
            with self.assertRaises(Unavailable):
                isolated(None, request)

    def test_language_cache_expiry_invalidation_and_session_preference(self):
        self.reader.preferred_language = "RU"
        self.reader.save()
        invalidate_language(self.reader.pk)
        self.assertEqual(language_for(self.reader), "ru")
        self.assertEqual(cache.get(f"eventhub:lang:{self.reader.pk}"), "RU")
        raw = cache._cache.get_client()
        key = cache.make_key(f"eventhub:lang:{self.reader.pk}")
        self.assertGreater(raw.ttl(key), 290)
        self.reader.preferred_language = "KZ"
        self.reader.save()
        invalidate_language(self.reader.pk)
        client = APIClient()
        client.force_login(self.reader)
        response = client.get(f"/api/events/v1/events/{self.event.pk}", HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(response.data["title"], "Django тәжірибелік сабағы")
        self.assertEqual(response["Content-Language"], "kk")
        self.assertEqual(translation.get_language(), "en")
        self.reader.preferred_language = "invalid"
        self.assertEqual(language_for(self.reader), "kk")
        invalidate_language(self.reader.pk)
        self.assertEqual(language_for(self.reader), "en")

    def test_real_public_cache_hit_invalidation_and_all_periodic_registrations(self):
        client = APIClient()
        # Delete only this isolated test cache namespace.
        raw = cache._cache.get_client()
        for key in raw.scan_iter(match="eventhub-tests:*"):
            raw.delete(key)
        first = client.get("/api/venues/v1/venues")
        self.assertEqual(first.status_code, 200)
        with self.assertNumQueries(0):
            second = client.get("/api/venues/v1/venues")
        self.assertEqual(second.data, first.data)
        client.force_authenticate(self.owner)
        venue = self.owner.venues.first()
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                client.patch(
                    f"/api/venues/v1/venues/{venue.pk}", {"name_en": "Updated hall"}
                ).status_code,
                200,
            )
        client.force_authenticate(None)
        self.assertEqual(
            client.get("/api/venues/v1/venues").data["results"][0]["name"], "Updated hall"
        )
        from settings.celery import app
        from settings.schedules import CELERY_BEAT_SCHEDULE

        app.autodiscover_tasks(force=True)
        self.assertEqual(len(CELERY_BEAT_SCHEDULE), 5)
        for schedule in CELERY_BEAT_SCHEDULE.values():
            self.assertIn(schedule["task"], app.tasks)

    def test_delayed_event_task_reports_current_database_status(self):
        Event.objects.filter(pk=self.event.pk).update(status=Event.Status.CANCELLED)
        notify_event_change.run(self.event.pk, "COMPLETED")
        self.assertTrue(mail.outbox)
        self.assertIn("Cancelled", mail.outbox[-1].body)
        self.assertNotIn("Completed", mail.outbox[-1].body)

    def test_http_rate_limit_returns_retry_after(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        for _ in range(10):
            response = client.post(
                "/api/bookings/v1/bookings", {"event": self.event.pk, "quantity": 1}
            )
            self.assertIn(response.status_code, [201, 409])
        response = client.post("/api/bookings/v1/bookings", {"event": self.event.pk, "quantity": 1})
        self.assertEqual(response.status_code, 429)
        self.assertGreaterEqual(int(response["Retry-After"]), 1)

    def test_service_cleanup_refuses_non_test_settings(self):
        from django.core.exceptions import ImproperlyConfigured

        from tests.utils import require_isolated_services

        with override_settings(ISOLATED_TEST_SERVICES=False):
            with self.assertRaises(ImproperlyConfigured):
                require_isolated_services()
