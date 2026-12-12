from settings.env.local import *  # noqa: F403

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://127.0.0.1:6391/12",
        "KEY_PREFIX": "eventhub-tests",
    }
}
SECURITY_REDIS_URL = "redis://127.0.0.1:6391/14"
CELERY_BROKER_URL = "redis://127.0.0.1:6391/13"
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_TASK_DEFAULT_QUEUE = "eventhub-tests"

ISOLATED_TEST_SERVICES = True
