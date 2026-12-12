from celery import shared_task

from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone, translation
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

from apps.events.models import Event
from apps.i18n import LANGUAGE_CODES, local_value
from apps.mail import notify
from apps.reviews.models import LOW_RATING, Review


@shared_task
def notify_low_rating(review_id: int) -> None:
    review = (
        Review.objects.select_related("event__organizer")
        .filter(pk=review_id, rating__lte=LOW_RATING)
        .first()
    )
    if review is None:
        return
    owner = review.event.organizer
    with translation.override(LANGUAGE_CODES.get(owner.preferred_language, "en")):
        notify(
            owner,
            _("Low event rating"),
            format_lazy(
                _("{event} received a rating of {rating}/5."),
                event=local_value(review.event, "title"),
                rating=review.rating,
            ),
        )


@shared_task
def send_review_digest() -> int:
    count = 0
    event_ids = list(
        Review.objects.filter(digest_sent_at__isnull=True)
        .values_list("event_id", flat=True)
        .distinct()
    )
    for event_id in event_ids:
        with transaction.atomic():
            event = Event.objects.select_for_update().select_related("organizer").get(pk=event_id)
            reviews = Review.objects.filter(event=event, digest_sent_at__isnull=True)
            ids = list(reviews.values_list("pk", flat=True))
            if not ids:
                continue
            stats = reviews.aggregate(average=Avg("rating"), count=Count("pk"))
            with translation.override(LANGUAGE_CODES.get(event.organizer.preferred_language, "en")):
                notify(
                    event.organizer,
                    _("Event review digest"),
                    format_lazy(
                        _("{event}: {count} new reviews, average rating {average}/5."),
                        event=local_value(event, "title"),
                        count=stats["count"],
                        average=round(stats["average"], 2),
                    ),
                )
            reviews.filter(pk__in=ids).update(digest_sent_at=timezone.now())
            count += len(ids)
    return count
