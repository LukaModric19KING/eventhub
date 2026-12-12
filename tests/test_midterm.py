from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import Event
from apps.reviews.models import Review
from apps.venues.models import Venue, VenueClosure


class MidtermTests(TestCase):
    def test_custom_user_and_five_real_apps(self):
        user = User.objects.create_user(
            "MIXED@EXAMPLE.COM", "local-value", first_name="Demo", last_name="Owner"
        )
        self.assertEqual(user.preferred_language, "EN")
        self.assertEqual(user.email, "mixed@example.com")
        self.assertTrue(user.check_password("local-value"))
        self.assertEqual(
            {
                model._meta.app_label
                for model in [User, Venue, VenueClosure, Event, Booking, Review]
            },
            {"auths", "venues", "events", "bookings", "reviews"},
        )

    def test_seed_constraints_and_admin_pages(self):
        call_command("seed", stdout=StringIO())
        call_command("seed", stdout=StringIO())
        self.assertEqual(Venue.objects.count(), 2)
        self.assertEqual(Event.objects.count(), 3)
        venue = Venue.objects.first()
        venue.capacity = 0
        with self.assertRaises(ValidationError):
            venue.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Venue.objects.filter(pk=venue.pk).update(capacity=0)
        admin = User.objects.create_superuser(
            "admin@example.com", "local-only", first_name="Demo", last_name="Admin"
        )
        self.client.force_login(admin)
        for route in [
            "",
            "auths/user/",
            "auths/user/add/",
            "venues/venue/",
            "venues/venueclosure/",
            "events/event/",
            "bookings/booking/",
            "reviews/review/",
        ]:
            with self.subTest(route=route):
                self.assertEqual(self.client.get("/admin/" + route).status_code, 200)
