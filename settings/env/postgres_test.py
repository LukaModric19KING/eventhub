from settings.conf import config
from settings.env.test import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("EVENTHUB_TEST_DB", default="eventhub_verify"),
        "USER": config("EVENTHUB_TEST_DB_USER", default="coursework"),
        "PASSWORD": "",
        "HOST": "127.0.0.1",
        "PORT": config("EVENTHUB_TEST_DB_PORT", default="5491"),
    }
}
