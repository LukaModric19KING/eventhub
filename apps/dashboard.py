from typing import Any

from django.db.models import Count
from django.http import HttpRequest

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import Event
from apps.reviews.models import Review
from apps.venues.models import Venue


def dashboard(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    context["cards"] = [
        ("Users", User.objects.count()),
        ("Venues", Venue.objects.count()),
        ("Published events", Event.objects.filter(status=Event.Status.PUBLISHED).count()),
        ("Bookings", Booking.objects.count()),
        ("Reviews", Review.objects.count()),
    ]
    context["event_counts"] = list(
        Event.objects.values("status").annotate(count=Count("pk")).order_by("status")
    )
    return context
