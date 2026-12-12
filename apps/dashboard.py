from typing import Any

from django.db.models import Count
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import Event
from apps.reviews.models import Review
from apps.venues.models import Venue


def dashboard(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    context["cards"] = [
        (_("Users"), User.objects.count()),
        (_("Venues"), Venue.objects.count()),
        (_("Published events"), Event.objects.filter(status=Event.Status.PUBLISHED).count()),
        (_("Bookings"), Booking.objects.count()),
        (_("Reviews"), Review.objects.count()),
    ]
    context["event_counts"] = list(
        Event.objects.values("status").annotate(count=Count("pk")).order_by("status")
    )
    return context
