from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

NAME_LENGTH = 150


class Venue(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="venues",
        verbose_name=_("Owner"),
    )
    name_en = models.CharField(_("Name (English)"), max_length=NAME_LENGTH)
    name_ru = models.CharField(_("Name (Russian)"), max_length=NAME_LENGTH)
    name_kk = models.CharField(_("Name (Kazakh)"), max_length=NAME_LENGTH)
    description_en = models.TextField(_("Description (English)"))
    description_ru = models.TextField(_("Description (Russian)"))
    description_kk = models.TextField(_("Description (Kazakh)"))
    address = models.CharField(_("Address"), max_length=255)
    capacity = models.PositiveIntegerField(_("Capacity"))
    is_active = models.BooleanField(_("Active"), default=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = _("Venue")
        verbose_name_plural = _("Venues")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0), name="venue_positive_capacity"
            )
        ]

    def __str__(self) -> str:
        return self.name_en

    def clean(self) -> None:
        if self.pk and self.events.filter(status="PUBLISHED", capacity__gt=self.capacity).exists():
            raise ValidationError(_("Capacity cannot invalidate a published event."))
        if self.pk and not self.is_active and self.events.filter(status="PUBLISHED").exists():
            raise ValidationError(_("Cancel published events before deactivating the venue."))


class VenueClosure(models.Model):
    venue = models.ForeignKey(
        Venue, on_delete=models.CASCADE, related_name="closures", verbose_name=_("Venue")
    )
    starts_at = models.DateTimeField(_("Starts at"))
    ends_at = models.DateTimeField(_("Ends at"))
    reason_en = models.TextField(_("Reason (English)"))
    reason_ru = models.TextField(_("Reason (Russian)"))
    reason_kk = models.TextField(_("Reason (Kazakh)"))
    reminder_sent_at = models.DateTimeField(_("Reminder sent at"), null=True, blank=True)

    class Meta:
        ordering = ["starts_at", "pk"]
        verbose_name = _("Venue closure")
        verbose_name_plural = _("Venue closures")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")), name="closure_valid_interval"
            )
        ]

    def __str__(self) -> str:
        return f"Closure {self.pk}"

    def clean(self) -> None:
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError(_("End must be after start."))
        if (
            self.venue_id
            and self.starts_at
            and self.ends_at
            and self.venue.events.filter(
                status="PUBLISHED", starts_at__lt=self.ends_at, ends_at__gt=self.starts_at
            ).exists()
        ):
            raise ValidationError(_("Closure conflicts with a published event."))
