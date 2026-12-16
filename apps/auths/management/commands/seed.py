from datetime import datetime, timedelta
from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.cache import invalidate_public
from apps.events.models import Event, Topic
from apps.reviews.models import Review
from apps.venues.models import Venue, VenueClosure

DEMO_PASSWORD = "Local-EventHub-Only-47!"
HOLD_MINUTES = 15


class Command(BaseCommand):
    help = "Create deterministic, translated local demo data. Safe to rerun; no deletion."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        owner = self.user("owner@example.com", "Venue", "Owner", now)
        reader = self.user("reader@example.com", "Demo", "Reader", now)
        self.user("unverified@example.com", "New", "Reader", None)
        venues = []
        for index, names in enumerate(
            [
                ("Community hall", "Общественный зал", "Қоғамдық зал"),
                ("Library room", "Зал библиотеки", "Кітапхана залы"),
            ]
        ):
            venue, _ = Venue.objects.get_or_create(
                owner=owner,
                name_en=names[0],
                defaults={
                    "name_ru": names[1],
                    "name_kk": names[2],
                    "description_en": "A space for community events.",
                    "description_ru": "Пространство для общественных мероприятий.",
                    "description_kk": "Қоғамдық іс-шараларға арналған орын.",
                    "address": f"Demo Street {index + 1}",
                    "capacity": 100,
                },
            )
            venues.append(venue)
        descriptions = {
            "description_en": "Learn and share experience.",
            "description_ru": "Учитесь и делитесь опытом.",
            "description_kk": "Үйреніңіз және тәжірибе бөлісіңіз.",
        }
        future, _ = Event.objects.get_or_create(
            organizer=owner,
            title_en="Django workshop",
            defaults={
                **descriptions,
                "title_ru": "Практикум Django",
                "title_kk": "Django тәжірибелік сабағы",
                "venue": venues[0],
                "starts_at": now + timedelta(days=1),
                "ends_at": now + timedelta(days=1, hours=2),
                "capacity": 20,
                "status": Event.Status.PUBLISHED,
            },
        )
        Event.objects.get_or_create(
            organizer=owner,
            title_en="Planning session",
            defaults={
                **descriptions,
                "title_ru": "Планирование",
                "title_kk": "Жоспарлау отырысы",
                "venue": venues[1],
                "starts_at": now + timedelta(days=2),
                "ends_at": now + timedelta(days=2, hours=1),
                "capacity": 10,
            },
        )
        past, _ = Event.objects.get_or_create(
            organizer=owner,
            title_en="Python meetup",
            defaults={
                **descriptions,
                "title_ru": "Встреча Python",
                "title_kk": "Python кездесуі",
                "venue": venues[0],
                "starts_at": now - timedelta(days=2),
                "ends_at": now - timedelta(days=2) + timedelta(hours=2),
                "capacity": 20,
                "status": Event.Status.COMPLETED,
            },
        )
        VenueClosure.objects.get_or_create(
            venue=venues[1],
            reason_en="Maintenance",
            defaults={
                "starts_at": now + timedelta(days=4),
                "ends_at": now + timedelta(days=5),
                "reason_ru": "Техническое обслуживание",
                "reason_kk": "Техникалық қызмет көрсету",
            },
        )
        Booking.objects.get_or_create(
            user=reader,
            event=future,
            status=Booking.Status.PENDING,
            defaults={"quantity": 2, "expires_at": now + timedelta(minutes=HOLD_MINUTES)},
        )
        Booking.objects.get_or_create(
            user=reader,
            event=past,
            status=Booking.Status.CONFIRMED,
            defaults={"quantity": 1, "expires_at": now - timedelta(days=2)},
        )
        Review.objects.get_or_create(
            author=reader,
            event=past,
            defaults={
                "rating": 5,
                "body_en": "Clear and useful.",
                "body_ru": "Понятно и полезно.",
                "body_kk": "Түсінікті және пайдалы.",
            },
        )
        topics = {}
        for slug, names in [
            ("web", ("Web development", "Веб-разработка", "Веб-әзірлеу")),
            ("python", ("Python", "Python", "Python")),
            ("community", ("Community", "Сообщество", "Қауымдастық")),
        ]:
            topics[slug], _created = Topic.objects.get_or_create(
                slug=slug,
                defaults=dict(zip(["name_en", "name_ru", "name_kk"], names)),
            )
        future.topics.add(topics["web"], topics["community"])
        past.topics.add(topics["python"], topics["community"])
        transaction.on_commit(invalidate_public)
        self.stdout.write(
            self.style.SUCCESS(
                "Demo users, venues, closure, events, topics, bookings and review ready."
            )
        )

    def user(self, email: str, first: str, last: str, verified: datetime | None) -> User:
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(
                email, DEMO_PASSWORD, first_name=first, last_name=last, email_verified_at=verified
            )
        return user
