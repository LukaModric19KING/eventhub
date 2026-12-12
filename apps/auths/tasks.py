from datetime import timedelta

from celery import shared_task

from django.db import transaction
from django.utils import timezone
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.common import queue
from apps.mail import notify
from apps.security import issue_verification

REMINDER_AGE = timedelta(hours=24)


@shared_task
def send_verification_email(user_id: int) -> None:
    user = User.objects.filter(pk=user_id, is_active=True, email_verified_at__isnull=True).first()
    if user is None:
        return
    token = issue_verification(user.pk)
    notify(
        user,
        _("Verify your EventHub email"),
        format_lazy(_("Your verification token (valid for 15 minutes): {token}"), token=token),
    )


@shared_task
def remind_unverified_users() -> int:
    count = 0
    for user_id in (
        User.objects.filter(
            is_active=True,
            email_verified_at__isnull=True,
            verification_reminder_sent_at__isnull=True,
            created_at__lte=timezone.now() - REMINDER_AGE,
        )
        .values_list("pk", flat=True)
        .iterator()
    ):
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user_id)
            if user.email_verified_at or user.verification_reminder_sent_at:
                continue
            user.verification_reminder_sent_at = timezone.now()
            user.save(update_fields=["verification_reminder_sent_at"])
            queue(send_verification_email, user.pk)
            count += 1
    return count
