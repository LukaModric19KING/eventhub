from unfold.forms import UserChangeForm, UserCreationForm

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User


class CreateUserForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "first_name", "last_name")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            from django.core.exceptions import ValidationError

            raise ValidationError(_("This email is already registered."))
        return email


class ChangeUserForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"

    def clean(self) -> dict:
        cleaned = super().clean()
        original = User.objects.filter(pk=self.instance.pk, is_superuser=True).first()
        if original and User.objects.filter(is_superuser=True).count() <= 1:
            if not all(cleaned.get(field) for field in ["is_superuser", "is_staff", "is_active"]):
                raise ValidationError(_("The last superuser cannot be demoted or deactivated."))
        return cleaned
