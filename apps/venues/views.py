from rest_framework.permissions import IsAuthenticated

from django.db.models import Q

from apps.venues.models import Venue, VenueClosure
from apps.venues.permissions import VenuePermission
from apps.venues.serializers import ClosureSerializer, VenueSerializer
from apps.venues.services import save_closure, save_venue
from apps.views import ResourceViewSet


class VenueViewSet(ResourceViewSet):
    permission_classes = [VenuePermission]
    serializer_class = VenueSerializer
    save_service = staticmethod(save_venue)
    cache_public = True

    def get_queryset(self):
        queryset = Venue.objects.select_related("owner")
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return queryset
        return queryset.filter(
            Q(is_active=True) | Q(owner_id=user.pk if user.is_authenticated else None)
        )


class ClosureViewSet(ResourceViewSet):
    permission_classes = [IsAuthenticated, VenuePermission]
    serializer_class = ClosureSerializer
    save_service = staticmethod(save_closure)

    def get_queryset(self):
        queryset = VenueClosure.objects.select_related("venue")
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(
            Q(venue__owner=self.request.user) | Q(venue__events__organizer=self.request.user)
        ).distinct()
