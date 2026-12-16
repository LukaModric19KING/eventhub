from django.db.models import (
    Avg,
    Case,
    Count,
    F,
    FloatField,
    IntegerField,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
    Value,
    When,
)
from django.db.models.functions import Coalesce, Greatest
from django.utils import timezone

from apps.bookings.models import Booking
from apps.events.models import Event
from apps.reviews.models import Review


def event_catalog() -> QuerySet[Event]:
    """Calculate independent aggregates without multiplying rows across M2M/FK joins."""
    now = timezone.now()
    active_bookings = (
        Booking.objects.filter(event_id=OuterRef("pk"))
        .filter(
            Q(status=Booking.Status.CONFIRMED)
            | Q(status=Booking.Status.PENDING, expires_at__gt=now)
        )
        .order_by()
        .values("event_id")
        .annotate(total=Sum("quantity"))
    )
    reviews = Review.objects.filter(event_id=OuterRef("pk")).order_by().values("event_id")
    return (
        Event.objects.select_related("venue", "organizer")
        .prefetch_related("topics")
        .annotate(
            reserved_seats=Coalesce(
                Subquery(active_bookings.values("total")[:1], output_field=IntegerField()), Value(0)
            ),
            reviews_count=Coalesce(
                Subquery(
                    reviews.annotate(total=Count("pk")).values("total")[:1],
                    output_field=IntegerField(),
                ),
                Value(0),
            ),
            average_rating=Subquery(
                reviews.annotate(average=Avg("rating")).values("average")[:1],
                output_field=FloatField(),
            ),
        )
        .annotate(
            available_seats=Case(
                When(
                    status=Event.Status.PUBLISHED,
                    starts_at__gt=now,
                    then=Greatest(F("capacity") - F("reserved_seats"), Value(0)),
                ),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
    )
