from celery import Celery

from settings.bootstrap import configure

configure()
app = Celery("eventhub")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
