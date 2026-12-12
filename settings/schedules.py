MINUTE = 60
HOUR = 60 * MINUTE
CELERY_BEAT_SCHEDULE = {
    "auths-unverified-reminders": {
        "task": "apps.auths.tasks.remind_unverified_users",
        "schedule": HOUR,
    },
    "venue-closure-reminders": {
        "task": "apps.venues.tasks.remind_upcoming_closures",
        "schedule": HOUR,
    },
    "complete-events": {"task": "apps.events.tasks.complete_finished_events", "schedule": MINUTE},
    "expire-bookings": {"task": "apps.bookings.tasks.expire_pending_bookings", "schedule": MINUTE},
    "review-digests": {"task": "apps.reviews.tasks.send_review_digest", "schedule": 24 * HOUR},
}
