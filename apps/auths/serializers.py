from rest_framework import serializers

from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from apps.auths.constants import INVALID_LOGIN
from apps.auths.models import User


class ProfileReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "preferred_language",
            "email_verified_at",
        ]
        read_only_fields = fields


class ProfileWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "preferred_language"]


class PublicUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "first_name", "last_name"]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    email = serializers.EmailField(max_length=254, validators=[])

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "password"]
        read_only_fields = ["id"]

    def validate_email(self, email: str) -> str:
        email = email.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(_("This email is already registered."))
        return email

    def validate(self, attrs: dict) -> dict:
        validate_password(
            attrs["password"],
            User(
                email=attrs["email"], first_name=attrs["first_name"], last_name=attrs["last_name"]
            ),
        )
        return attrs

    def create(self, validated_data: dict) -> User:
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": _("This email is already registered.")}
            ) from None


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs: dict) -> dict:
        user = User.objects.filter(email__iexact=attrs["email"].strip()).first()
        if user is None:
            User().set_password(attrs["password"])
        if user is None or not user.check_password(attrs["password"]) or not user.is_active:
            raise serializers.ValidationError(INVALID_LOGIN)
        attrs["user"] = user
        return attrs
