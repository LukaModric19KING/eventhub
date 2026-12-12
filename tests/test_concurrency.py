from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest import skipUnless

from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.bookings.services import save_booking
from apps.common import Conflict
from apps.events.models import Event
from apps.venues.models import Venue


@skipUnless(
    connection.vendor == "postgresql",
    "PostgreSQL row-lock concurrency check; SQLite does not implement these locks.",
)
@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class ConcurrentBookingTests(TransactionTestCase):
    def test_two_requests_cannot_reserve_the_last_seat(self):
        now = timezone.now()
        owner = User.objects.create_user(
            "owner@example.com", first_name="Venue", last_name="Owner", email_verified_at=now
        )
        readers = [
            User.objects.create_user(
                f"reader{i}@example.com",
                first_name="Demo",
                last_name="Reader",
                email_verified_at=now,
            )
            for i in range(2)
        ]
        venue = Venue.objects.create(
            owner=owner,
            name_en="Hall",
            name_ru="Зал",
            name_kk="Зал",
            description_en="Demo",
            description_ru="Пример",
            description_kk="Үлгі",
            address="Demo",
            capacity=1,
        )
        event = Event.objects.create(
            organizer=owner,
            venue=venue,
            title_en="Meetup",
            title_ru="Встреча",
            title_kk="Кездесу",
            description_en="Demo",
            description_ru="Пример",
            description_kk="Үлгі",
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=1),
            capacity=1,
            status=Event.Status.PUBLISHED,
        )
        barrier = Barrier(2)

        def reserve(user_id):
            close_old_connections()
            try:
                user = User.objects.get(pk=user_id)
                barrier.wait(timeout=10)
                try:
                    save_booking(user, {"event": Event.objects.get(pk=event.pk), "quantity": 1})
                    return "reserved"
                except Conflict:
                    return "full"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, [u.pk for u in readers]))
        self.assertCountEqual(results, ["reserved", "full"])
        self.assertEqual(Booking.objects.filter(event=event, status="PENDING").count(), 1)
