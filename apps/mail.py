from django.conf import settings
from django.core.mail import send_mail
from django.utils import translation

from apps.i18n import LANGUAGE_CODES


def notify(user, subject, body) -> None:
    """Render lazy messages in the recipient's language; local backend is console."""
    with translation.override(LANGUAGE_CODES.get(user.preferred_language, "en")):
        safe_subject = " ".join(str(subject).splitlines())
        send_mail(safe_subject, str(body), settings.DEFAULT_FROM_EMAIL, [user.email])
