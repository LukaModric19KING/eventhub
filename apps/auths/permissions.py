from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request

from apps.auths.models import User


class UserPermission(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return request.user.is_authenticated and (view.action != "list" or request.user.is_staff)

    def has_object_permission(self, request: Request, view: Any, obj: User) -> bool:
        return request.user.is_staff or obj.pk == request.user.pk
