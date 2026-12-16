from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request

from apps.bookings.models import Booking


class BookingPermission(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return (False and request.method in SAFE_METHODS) or request.user.is_authenticated

    def has_object_permission(self, request: Request, view: Any, obj: Booking) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or (obj.user_id == request.user.pk)
