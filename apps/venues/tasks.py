from datetime import timedelta

from celery import shared_task

from django.db import transaction
from django.utils import timezone, translation
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

from apps.i18n import LANGUAGE_CODES, local_value
from apps.mail import notify
from apps.venues.models import VenueClosure

CLOSURE_REMINDER_WINDOW = timedelta(hours=24)


def closure_message(closure: VenueClosure, reminder: bool = False) -> None:
    owner = closure.venue.owner
    with translation.override(LANGUAGE_CODES.get(owner.preferred_language, "en")):
        subject = _("Upcoming venue closure") if reminder else _("Venue closure recorded")
        body = format_lazy(
            _("{venue}: {reason}. From {start} until {end}."),
            venue=local_value(closure.venue, "name"),
            reason=local_value(closure, "reason"),
            start=closure.starts_at,
            end=closure.ends_at,
        )
        notify(owner, subject, body)


@shared_task
def notify_closure_created(closure_id: int) -> None:
    closure = VenueClosure.objects.select_related("venue__owner").filter(pk=closure_id).first()
    if closure is not None:
        closure_message(closure)


@shared_task
def remind_upcoming_closures() -> int:
    count = 0
    ids = VenueClosure.objects.filter(
        reminder_sent_at__isnull=True,
        starts_at__gte=timezone.now(),
        starts_at__lte=timezone.now() + CLOSURE_REMINDER_WINDOW,
    ).values_list("pk", flat=True)
    for pk in ids.iterator():
        with transaction.atomic():
            closure = (
                VenueClosure.objects.select_for_update()
                .select_related("venue__owner")
                .filter(pk=pk, reminder_sent_at__isnull=True)
                .first()
            )
            if closure is None:
                continue
            closure_message(closure, True)
            closure.reminder_sent_at = timezone.now()
            closure.save(update_fields=["reminder_sent_at"])
            count += 1
    return count
