from datetime import timedelta

from rest_framework.exceptions import PermissionDenied, ValidationError

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.common import Conflict, queue, save_clean
from apps.events.models import Event
from apps.events.services import HOLD_MINUTES, eligible_event, lock_event, reserved_seats


def expire_locked(event: Event) -> None:
    from apps.bookings.tasks import notify_booking_status

    expired = event.bookings.filter(status=Booking.Status.PENDING, expires_at__lte=timezone.now())
    ids = list(expired.values_list("pk", flat=True))
    expired.update(status=Booking.Status.EXPIRED)
    for pk in ids:
        queue(notify_booking_status, pk, Booking.Status.EXPIRED)


def save_booking(user: User, data: dict, instance: Booking | None = None) -> Booking:
    from apps.bookings.tasks import notify_booking_status

    if not user.email_verified_at:
        raise PermissionDenied(_("Verify your email first."))
    with transaction.atomic():
        event = data.get("event", instance.event if instance else None)
        if instance and event.pk != instance.event_id:
            raise ValidationError(_("Event cannot be changed."))
        event = lock_event(event.pk)
        eligible_event(event)
        expire_locked(event)
        obj = (
            Booking.objects.select_for_update().get(pk=instance.pk)
            if instance
            else Booking(
                user=user, event=event, expires_at=timezone.now() + timedelta(minutes=HOLD_MINUTES)
            )
        )
        if instance and obj.status != Booking.Status.PENDING:
            raise Conflict(_("Only pending bookings can be edited."))
        quantity = data.get("quantity", obj.quantity)
        if quantity is None or quantity < 1:
            raise ValidationError(_("Quantity must be positive."))
        if reserved_seats(event, exclude=obj.pk) + quantity > event.capacity:
            raise Conflict(_("Not enough seats."))
        if (
            not instance
            and Booking.objects.filter(
                user=user,
                event=event,
                status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
            ).exists()
        ):
            raise Conflict(_("An active booking already exists."))
        obj.quantity = quantity
        save_clean(obj)
        queue(notify_booking_status, obj.pk, obj.status)
        return obj


def transition_booking(user: User, booking: Booking, target: str) -> Booking:
    from apps.bookings.tasks import notify_booking_status

    with transaction.atomic():
        event = lock_event(booking.event_id)
        obj = Booking.objects.select_for_update().get(pk=booking.pk)
        if obj.user_id != user.pk and not user.is_staff:
            raise PermissionDenied
        if obj.status == target:
            return obj
        if target == Booking.Status.CONFIRMED:
            eligible_event(event)
            if obj.status != Booking.Status.PENDING or obj.expires_at <= timezone.now():
                raise Conflict(_("Booking has expired or cannot be confirmed."))
        elif target == Booking.Status.CANCELLED:
            if (
                obj.status not in [Booking.Status.PENDING, Booking.Status.CONFIRMED]
                or event.status == event.Status.COMPLETED
            ):
                raise Conflict
        else:
            raise Conflict
        obj.status = target
        obj.save(update_fields=["status"])
        queue(notify_booking_status, obj.pk, target)
        return obj
