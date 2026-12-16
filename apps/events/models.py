from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

TITLE_LENGTH = 200
TOPIC_SLUG_LENGTH = 80


class Topic(models.Model):
    slug = models.SlugField(_("Slug"), max_length=TOPIC_SLUG_LENGTH, unique=True)
    name_en = models.CharField(_("Name (English)"), max_length=TITLE_LENGTH)
    name_ru = models.CharField(_("Name (Russian)"), max_length=TITLE_LENGTH)
    name_kk = models.CharField(_("Name (Kazakh)"), max_length=TITLE_LENGTH)

    class Meta:
        ordering = ["slug", "pk"]
        verbose_name = _("Topic")
        verbose_name_plural = _("Topics")

    def __str__(self) -> str:
        return self.name_en


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        PUBLISHED = "PUBLISHED", _("Published")
        CANCELLED = "CANCELLED", _("Cancelled")
        COMPLETED = "COMPLETED", _("Completed")

    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="events",
        verbose_name=_("Organizer"),
    )
    venue = models.ForeignKey(
        "venues.Venue", on_delete=models.PROTECT, related_name="events", verbose_name=_("Venue")
    )
    title_en = models.CharField(_("Title (English)"), max_length=TITLE_LENGTH)
    title_ru = models.CharField(_("Title (Russian)"), max_length=TITLE_LENGTH)
    title_kk = models.CharField(_("Title (Kazakh)"), max_length=TITLE_LENGTH)
    description_en = models.TextField(_("Description (English)"))
    description_ru = models.TextField(_("Description (Russian)"))
    description_kk = models.TextField(_("Description (Kazakh)"))
    topics = models.ManyToManyField(
        Topic, related_name="events", blank=True, verbose_name=_("Topics")
    )
    starts_at = models.DateTimeField(_("Starts at"))
    ends_at = models.DateTimeField(_("Ends at"))
    capacity = models.PositiveIntegerField(_("Capacity"))
    status = models.CharField(
        _("Status"), max_length=10, choices=Status.choices, default=Status.DRAFT
    )

    class Meta:
        ordering = ["starts_at", "pk"]
        verbose_name = _("Event")
        verbose_name_plural = _("Events")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")), name="event_valid_interval"
            ),
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0), name="event_positive_capacity"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["DRAFT", "PUBLISHED", "CANCELLED", "COMPLETED"]),
                name="event_valid_status",
            ),
        ]

    def __str__(self) -> str:
        return self.title_en

    def clean(self) -> None:
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError(_("End must be after start."))
        if self.venue_id:
            if not self.venue.is_active or self.capacity > self.venue.capacity:
                raise ValidationError(_("Venue is inactive or capacity is too small."))
            if (
                self.starts_at
                and self.ends_at
                and self.venue.closures.filter(
                    starts_at__lt=self.ends_at, ends_at__gt=self.starts_at
                ).exists()
            ):
                raise ValidationError(_("Event overlaps a venue closure."))
