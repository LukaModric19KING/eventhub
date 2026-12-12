from settings.base import *  # noqa: F403
from settings.conf import config

DEBUG = False
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("EVENTHUB_DB_NAME"),
        "USER": config("EVENTHUB_DB_USER"),
        "PASSWORD": config("EVENTHUB_DB_PASSWORD"),
        "HOST": config("EVENTHUB_DB_HOST", default="localhost"),
        "PORT": config("EVENTHUB_DB_PORT", default=5432, cast=int),
    }
}
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
