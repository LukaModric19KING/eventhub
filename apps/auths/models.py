from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _

NAME_LENGTH = 50


class UserManager(BaseUserManager):
    def create_user(self, email: str, password: str | None = None, **extra_fields: Any) -> "User":
        if not email or not extra_fields.get("first_name") or not extra_fields.get("last_name"):
            raise ValueError(_("Email, first name and last name are required."))
        user = self.model(email=self.normalize_email(email).strip().lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str, password: str | None = None, **extra_fields: Any
    ) -> "User":
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError(_("Superuser must have is_staff=True and is_superuser=True."))
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(_("Email"), unique=True)
    first_name = models.CharField(_("First name"), max_length=NAME_LENGTH)
    last_name = models.CharField(_("Last name"), max_length=NAME_LENGTH)
    is_active = models.BooleanField(_("Active"), default=True)
    is_staff = models.BooleanField(_("Staff"), default=False)

    class Language(models.TextChoices):
        EN = "EN", _("English")
        RU = "RU", _("Russian")
        KZ = "KZ", _("Kazakh")

    preferred_language = models.CharField(
        _("Preferred language"), max_length=2, choices=Language.choices, default=Language.EN
    )
    email_verified_at = models.DateTimeField(_("Email verified at"), null=True, blank=True)
    verification_reminder_sent_at = models.DateTimeField(
        _("Verification reminder sent at"), null=True, blank=True
    )
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        ordering = ["email", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower("email"), name="auths_email_lower_unique"
            )
        ]

    def __str__(self) -> str:
        return self.email

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self) -> str:
        return self.first_name
