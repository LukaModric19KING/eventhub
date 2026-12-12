from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        CONFIRMED = "CONFIRMED", _("Confirmed")
        CANCELLED = "CANCELLED", _("Cancelled")
        EXPIRED = "EXPIRED", _("Expired")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name=_("User"),
    )
    event = models.ForeignKey(
        "events.Event", on_delete=models.PROTECT, related_name="bookings", verbose_name=_("Event")
    )
    quantity = models.PositiveIntegerField(_("Quantity"))
    status = models.CharField(
        _("Status"), max_length=10, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    expires_at = models.DateTimeField(_("Expires at"))

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = _("Booking")
        verbose_name_plural = _("Bookings")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="booking_positive_quantity"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["PENDING", "CONFIRMED", "CANCELLED", "EXPIRED"]),
                name="booking_valid_status",
            ),
            models.UniqueConstraint(
                fields=["user", "event"],
                condition=models.Q(status__in=["PENDING", "CONFIRMED"]),
                name="one_active_booking",
            ),
        ]

    def __str__(self) -> str:
        return f"Booking {self.pk}"
