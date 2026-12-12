import os

from settings.conf import ENV_ID


def configure() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{ENV_ID}")
