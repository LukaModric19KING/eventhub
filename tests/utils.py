from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def require_isolated_services() -> None:
    if not getattr(settings, "ISOLATED_TEST_SERVICES", False):
        raise ImproperlyConfigured(
            "Use settings.env.test or settings.env.postgres_test for service tests."
        )
