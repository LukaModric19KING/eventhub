from typing import Any

from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from django.db import transaction
from django.db.models import QuerySet
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.auths.constants import ACCESS_HEADER, REFRESH_HEADER
from apps.auths.models import User
from apps.auths.permissions import UserPermission
from apps.auths.serializers import (
    LoginSerializer,
    ProfileReadSerializer,
    ProfileWriteSerializer,
    RegisterSerializer,
)
from apps.auths.tasks import send_verification_email
from apps.common import Conflict, find, queue, validated
from apps.filters import UserQuerySerializer
from apps.i18n import invalidate_language
from apps.security import consume_verification, rate_limit
from apps.views import CollectionMixin


class VerificationSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256)


class PasswordConfirmationSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class UserViewSet(CollectionMixin, ViewSet):
    permission_classes = [UserPermission]
    query_serializer_class = UserQuerySerializer
    filter_fields = {"is_active": "is_active", "preferred_language": "preferred_language"}
    search_fields = ("email", "first_name", "last_name")

    def queryset(self, request: Request) -> QuerySet[User]:
        return (
            User.objects.all() if request.user.is_staff else User.objects.filter(pk=request.user.pk)
        )

    def get_queryset(self) -> QuerySet[User]:
        return self.queryset(self.request)

    def serialize(self, obj: Any, many: bool = False) -> Any:
        return ProfileReadSerializer(obj, many=many).data

    def object(self, request: Request, pk: str | None) -> User:
        obj = find(self.queryset(request), pk)
        self.check_object_permissions(request, obj)
        return obj

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    @rate_limit(scope="ip", limit=10, period=60)
    def register(self, request: Request) -> Response:
        with transaction.atomic():
            user = validated(RegisterSerializer(data=request.data)).save()
            queue(send_verification_email, user.pk)
        return Response(ProfileReadSerializer(user).data, status=status.HTTP_201_CREATED)

    def create(self, request: Request) -> Response:
        # Authenticated staff creation uses the same safe registration fields.
        if not request.user.is_staff:
            raise PermissionDenied
        return self.register(request)

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    @rate_limit(scope="user_or_ip", limit=20, period=60)
    def login(self, request: Request) -> Response:
        user = validated(LoginSerializer(data=request.data)).validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response(
            ProfileReadSerializer(user).data,
            headers={ACCESS_HEADER: str(refresh.access_token), REFRESH_HEADER: str(refresh)},
        )

    @action(detail=False, methods=["get", "patch"])
    def me(self, request: Request) -> Response:
        if request.method == "PATCH":
            return self.patch_user(request, request.user)
        return Response(ProfileReadSerializer(request.user).data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(ProfileReadSerializer(self.object(request, pk)).data)

    def patch_user(self, request: Request, user: User) -> Response:
        validated(ProfileWriteSerializer(user, data=request.data, partial=True)).save()
        invalidate_language(user.pk)
        return Response(ProfileReadSerializer(user).data)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:
        return self.patch_user(request, self.object(request, pk))

    def update(self, request: Request, pk: str | None = None) -> Response:
        return self.partial_update(request, pk)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        user = self.object(request, pk)
        if not request.user.is_staff:
            password = validated(PasswordConfirmationSerializer(data=request.data)).validated_data[
                "password"
            ]
            if not user.check_password(password):
                raise PermissionDenied(_("Password confirmation is required."))
        try:
            with transaction.atomic():
                # Lock all superusers consistently so concurrent deletes keep at least one.
                superusers = list(
                    User.objects.select_for_update().filter(is_superuser=True).order_by("pk")
                )
                user = User.objects.select_for_update().get(pk=user.pk)
                if user.is_superuser and len(superusers) <= 1:
                    raise Conflict(_("The last superuser cannot be deleted."))
                user.delete()
        except ProtectedError as exc:
            raise Conflict from exc
        invalidate_language(user.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"], url_path="verification-request")
    @rate_limit(scope="user", limit=2, period=60)
    def verification_request(self, request: Request) -> Response:
        with transaction.atomic():
            queue(send_verification_email, request.user.pk)
        return Response({"detail": _("Verification requested.")})

    @action(
        detail=False,
        methods=["post"],
        url_path="verification-confirm",
        permission_classes=[AllowAny],
    )
    @rate_limit(scope="ip", limit=10, period=60)
    def verification_confirm(self, request: Request) -> Response:
        token = validated(VerificationSerializer(data=request.data)).validated_data["token"]
        user_id = consume_verification(token)
        user = User.objects.filter(pk=user_id, is_active=True).first()
        if user is None:
            raise serializers.ValidationError(_("Invalid or expired verification token."))
        if user.email_verified_at is None:
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at"])
        return Response({"detail": _("Email verified.")})


class HeaderTokenRefreshView(TokenRefreshView):
    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            response[ACCESS_HEADER] = response.data.pop("access")
            response.data.pop("refresh", None)
        return response
