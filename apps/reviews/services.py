from rest_framework.exceptions import PermissionDenied, ValidationError

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.common import assign, queue, save_clean
from apps.events.models import Event
from apps.events.services import lock_event
from apps.reviews.models import LOW_RATING, Review


def save_review(user: User, data: dict, instance: Review | None = None) -> Review:
    from apps.reviews.tasks import notify_low_rating

    with transaction.atomic():
        event = data.get("event", instance.event if instance else None)
        if instance and event.pk != instance.event_id:
            raise ValidationError(_("Event cannot be changed."))
        event = lock_event(event.pk)
        if (
            event.status != Event.Status.COMPLETED
            or not Booking.objects.filter(
                event=event,
                user=instance.author if instance else user,
                status=Booking.Status.CONFIRMED,
            ).exists()
        ):
            raise PermissionDenied(_("A completed event and confirmed booking are required."))
        if instance is None and Review.objects.filter(event=event, author=user).exists():
            raise ValidationError(_("You have already reviewed this event."))
        obj = (
            Review.objects.select_for_update().get(pk=instance.pk)
            if instance
            else Review(author=user, event=event)
        )
        save_clean(assign(obj, data))
        if instance is None and obj.rating <= LOW_RATING:
            queue(notify_low_rating, obj.pk)
        return obj
