from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

MIN_RATING = 1
MAX_RATING = 5
LOW_RATING = 2


class Review(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name=_("Author"),
    )
    event = models.ForeignKey(
        "events.Event", on_delete=models.PROTECT, related_name="reviews", verbose_name=_("Event")
    )
    rating = models.PositiveSmallIntegerField(
        _("Rating"), validators=[MinValueValidator(MIN_RATING), MaxValueValidator(MAX_RATING)]
    )
    body_en = models.TextField(_("Review (English)"))
    body_ru = models.TextField(_("Review (Russian)"))
    body_kk = models.TextField(_("Review (Kazakh)"))
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    digest_sent_at = models.DateTimeField(_("Digest sent at"), null=True, blank=True)

    class Meta:
        ordering = ["created_at", "pk"]
        verbose_name = _("Review")
        verbose_name_plural = _("Reviews")
        constraints = [
            models.UniqueConstraint(fields=["author", "event"], name="one_review_per_event"),
            models.CheckConstraint(
                condition=models.Q(rating__gte=MIN_RATING, rating__lte=MAX_RATING),
                name="review_valid_rating",
            ),
        ]

    def __str__(self) -> str:
        return f"Review {self.pk}"
