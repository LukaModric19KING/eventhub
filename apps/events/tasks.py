from celery import shared_task

from django.db import transaction
from django.utils import timezone, translation
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.cache import invalidate_public
from apps.common import queue
from apps.events.models import Event
from apps.i18n import LANGUAGE_CODES, local_value
from apps.mail import notify


@shared_task
def notify_event_change(event_id: int, change: str) -> None:
    event = Event.objects.select_related("organizer").filter(pk=event_id).first()
    if event is None:
        return
    user_ids = event.bookings.values_list("user_id", flat=True)
    recipients = User.objects.filter(pk__in=user_ids) | User.objects.filter(pk=event.organizer_id)
    for user in recipients.distinct():
        with translation.override(LANGUAGE_CODES.get(user.preferred_language, "en")):
            label = event.get_status_display()
            notify(
                user,
                _("Event status updated"),
                format_lazy(
                    _("{event}: {status}."), event=local_value(event, "title"), status=label
                ),
            )


@shared_task
def complete_finished_events() -> int:
    from apps.events.services import lock_event

    count = 0
    ids = list(
        Event.objects.filter(
            status=Event.Status.PUBLISHED, ends_at__lte=timezone.now()
        ).values_list("pk", flat=True)
    )
    for event_id in ids:
        with transaction.atomic():
            try:
                event = lock_event(event_id)
            except Event.DoesNotExist:
                continue
            if event.status != Event.Status.PUBLISHED or event.ends_at > timezone.now():
                continue
            event.status = Event.Status.COMPLETED
            event.save(update_fields=["status"])
            queue(notify_event_change, event.pk, Event.Status.COMPLETED)
            transaction.on_commit(invalidate_public)
            count += 1
    return count
