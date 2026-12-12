from celery import shared_task

from django.db import transaction
from django.utils import timezone, translation
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

from apps.bookings.models import Booking
from apps.common import queue
from apps.events.services import lock_event
from apps.i18n import LANGUAGE_CODES, local_value
from apps.mail import notify


@shared_task
def notify_booking_status(booking_id: int, status: str) -> None:
    booking = Booking.objects.select_related("user", "event").filter(pk=booking_id).first()
    if booking is None:
        return
    with translation.override(LANGUAGE_CODES.get(booking.user.preferred_language, "en")):
        # Report the current DB state, so a delayed old task cannot claim a stale status.
        label = booking.get_status_display()
        notify(
            booking.user,
            _("Booking status updated"),
            format_lazy(
                _("Booking {id} for {event}: {status}; seats: {quantity}."),
                id=booking.pk,
                event=local_value(booking.event, "title"),
                status=label,
                quantity=booking.quantity,
            ),
        )


@shared_task
def expire_pending_bookings() -> int:
    count = 0
    events = (
        Booking.objects.filter(status=Booking.Status.PENDING, expires_at__lte=timezone.now())
        .values_list("event_id", flat=True)
        .distinct()
    )
    for event_id in list(events):
        with transaction.atomic():
            event = lock_event(event_id)
            expired = event.bookings.filter(
                status=Booking.Status.PENDING, expires_at__lte=timezone.now()
            )
            ids = list(expired.values_list("pk", flat=True))
            count += expired.update(status=Booking.Status.EXPIRED)
            for pk in ids:
                queue(notify_booking_status, pk, Booking.Status.EXPIRED)
    return count
