from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request

from apps.venues.models import Venue, VenueClosure


class VenuePermission(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return (True and request.method in SAFE_METHODS) or request.user.is_authenticated

    def has_object_permission(self, request: Request, view: Any, obj: Venue | VenueClosure) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or (
            getattr(obj, "owner_id", None) == request.user.pk
            or (hasattr(obj, "venue") and obj.venue.owner_id == request.user.pk)
        )
