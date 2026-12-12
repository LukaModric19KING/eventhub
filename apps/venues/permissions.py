from rest_framework.permissions import SAFE_METHODS, BasePermission


class VenuePermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        return (True and request.method in SAFE_METHODS) or request.user.is_authenticated

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or (
            getattr(obj, "owner_id", None) == request.user.pk
            or (hasattr(obj, "venue") and obj.venue.owner_id == request.user.pk)
        )
