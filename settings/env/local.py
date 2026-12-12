from settings.base import *  # noqa: F403
from settings.conf import DB_PATH

DEBUG = True
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": DB_PATH}}
