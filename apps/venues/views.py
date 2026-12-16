from rest_framework.permissions import IsAuthenticated

from django.db.models import Q, QuerySet

from apps.filters import ClosureQuerySerializer, VenueQuerySerializer
from apps.venues.models import Venue, VenueClosure
from apps.venues.permissions import VenuePermission
from apps.venues.serializers import (
    ClosureReadSerializer,
    ClosureWriteSerializer,
    VenueReadSerializer,
    VenueWriteSerializer,
)
from apps.venues.services import save_closure, save_venue
from apps.views import ResourceViewSet


class VenueViewSet(ResourceViewSet):
    permission_classes = [VenuePermission]
    read_serializer_class = VenueReadSerializer
    write_serializer_class = VenueWriteSerializer
    query_serializer_class = VenueQuerySerializer
    filter_fields = {"is_active": "is_active", "min_capacity": "capacity__gte"}
    search_fields = ("name_en", "name_ru", "name_kk", "address")
    save_service = staticmethod(save_venue)
    cache_public = True

    def get_queryset(self) -> QuerySet[Venue]:
        queryset = Venue.objects.select_related("owner")
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return queryset
        return queryset.filter(
            Q(is_active=True) | Q(owner_id=user.pk if user.is_authenticated else None)
        )


class ClosureViewSet(ResourceViewSet):
    permission_classes = [IsAuthenticated, VenuePermission]
    read_serializer_class = ClosureReadSerializer
    write_serializer_class = ClosureWriteSerializer
    query_serializer_class = ClosureQuerySerializer
    filter_fields = {
        "venue": "venue_id",
        "starts_after": "starts_at__gte",
        "starts_before": "starts_at__lte",
    }
    search_fields = ("reason_en", "reason_ru", "reason_kk")
    save_service = staticmethod(save_closure)

    def get_queryset(self) -> QuerySet[VenueClosure]:
        queryset = VenueClosure.objects.select_related("venue")
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(
            Q(venue__owner=self.request.user) | Q(venue__events__organizer=self.request.user)
        ).distinct()
