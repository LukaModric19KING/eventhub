from rest_framework.exceptions import PermissionDenied, ValidationError

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.cache import invalidate_public
from apps.common import Conflict, assign, find, queue, save_clean
from apps.events.models import Event, Topic
from apps.venues.models import Venue

HOLD_MINUTES = 15


def lock_event(event_id: int) -> Event:
    """All state changes lock venue before event, including booking writes."""
    venue_id = Event.objects.values_list("venue_id", flat=True).get(pk=event_id)
    Venue.objects.select_for_update().get(pk=venue_id)
    return Event.objects.select_for_update().select_related("venue", "organizer").get(pk=event_id)


def reserved_seats(event: Event, exclude: int | None = None) -> int:
    bookings = Booking.objects.filter(event=event).filter(
        Q(status=Booking.Status.CONFIRMED)
        | Q(status=Booking.Status.PENDING, expires_at__gt=timezone.now())
    )
    if exclude:
        bookings = bookings.exclude(pk=exclude)
    return bookings.aggregate(total=Sum("quantity"))["total"] or 0


def eligible_event(event: Event) -> None:
    if event.status != Event.Status.PUBLISHED or event.starts_at <= timezone.now():
        raise Conflict(_("Event is not open for booking."))
    if (
        not event.venue.is_active
        or event.venue.closures.filter(
            starts_at__lt=event.ends_at, ends_at__gt=event.starts_at
        ).exists()
    ):
        raise Conflict(_("Venue is unavailable."))


def save_event(user: User, data: dict, instance: Event | None = None) -> Event:
    topics = data.pop("topics", None)
    with transaction.atomic():
        venue = data.get("venue", instance.venue if instance else None)
        if instance and venue.pk != instance.venue_id:
            raise ValidationError(_("Venue cannot be changed."))
        venue = Venue.objects.select_for_update().get(pk=venue.pk)
        if venue.owner_id != user.pk and not user.is_staff:
            raise PermissionDenied
        if not user.email_verified_at:
            raise PermissionDenied(_("Verify your email first."))
        obj = lock_event(instance.pk) if instance else Event(organizer=user)
        if instance and obj.status != Event.Status.DRAFT:
            raise Conflict(_("Only draft events can be edited."))
        if "starts_at" in data and data["starts_at"] <= timezone.now():
            raise ValidationError(_("Event must start in the future."))
        save_clean(assign(obj, data))
        if topics is not None:
            topic_ids = {topic.pk for topic in topics}
            locked_topics = list(
                Topic.objects.select_for_update().filter(pk__in=topic_ids).order_by("pk")
            )
            if len(locked_topics) != len(topic_ids):
                raise ValidationError({"topics": _("One or more topics are unavailable.")})
            obj.topics.set(locked_topics)
        transaction.on_commit(invalidate_public)
        return obj


def save_topic(user: User, data: dict, instance: Topic | None = None) -> Topic:
    if not user.is_staff:
        raise PermissionDenied
    with transaction.atomic():
        obj = find(Topic.objects.select_for_update(), instance.pk) if instance else Topic()
        save_clean(assign(obj, data))
        transaction.on_commit(invalidate_public)
        return obj


def transition_event(user: User, event: Event, target: str) -> Event:
    from apps.bookings.tasks import notify_booking_status
    from apps.events.tasks import notify_event_change

    with transaction.atomic():
        obj = lock_event(event.pk)
        if obj.organizer_id != user.pk and not user.is_staff:
            raise PermissionDenied
        if obj.status == target:
            return obj
        if target == Event.Status.PUBLISHED:
            if not user.email_verified_at:
                raise PermissionDenied(_("Verify your email first."))
            if obj.status != Event.Status.DRAFT or obj.starts_at <= timezone.now():
                raise Conflict
            obj.status = target
            save_clean(obj)
        elif target == Event.Status.CANCELLED:
            if obj.status not in [Event.Status.DRAFT, Event.Status.PUBLISHED]:
                raise Conflict
            ids = list(
                obj.bookings.filter(
                    status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
                ).values_list("pk", flat=True)
            )
            obj.bookings.filter(pk__in=ids).update(status=Booking.Status.CANCELLED)
            for booking_id in ids:
                queue(notify_booking_status, booking_id, Booking.Status.CANCELLED)
            obj.status = target
            obj.save(update_fields=["status"])
        else:
            raise Conflict
        queue(notify_event_change, obj.pk, target)
        transaction.on_commit(invalidate_public)
        return obj
