from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request

from apps.events.models import Event, Topic


class EventPermission(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return (True and request.method in SAFE_METHODS) or request.user.is_authenticated

    def has_object_permission(self, request: Request, view: Any, obj: Event) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or (obj.organizer_id == request.user.pk)


class TopicPermission(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return request.method in SAFE_METHODS or (
            request.user.is_authenticated and request.user.is_staff
        )

    def has_object_permission(self, request: Request, view: Any, obj: Topic) -> bool:
        return request.method in SAFE_METHODS or request.user.is_staff
