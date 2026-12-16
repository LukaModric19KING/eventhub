from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from django.db.models import Avg, Count, Q, QuerySet

from apps.events.models import Event
from apps.events.permissions import EventPermission
from apps.events.serializers import EventReadSerializer, EventWriteSerializer
from apps.events.services import reserved_seats, save_event, transition_event
from apps.filters import EventQuerySerializer
from apps.views import ResourceViewSet


class EventViewSet(ResourceViewSet):
    permission_classes = [EventPermission]
    read_serializer_class = EventReadSerializer
    write_serializer_class = EventWriteSerializer
    query_serializer_class = EventQuerySerializer
    filter_fields = {
        "venue": "venue_id",
        "status": "status",
        "starts_after": "starts_at__gte",
        "starts_before": "starts_at__lte",
    }
    search_fields = (
        "title_en",
        "title_ru",
        "title_kk",
        "description_en",
        "description_ru",
        "description_kk",
    )
    save_service = staticmethod(save_event)
    cache_public = True

    def get_queryset(self) -> QuerySet[Event]:
        queryset = Event.objects.select_related("venue", "organizer")
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return queryset
        visibility = Q(status__in=[Event.Status.PUBLISHED, Event.Status.COMPLETED])
        if user.is_authenticated:
            visibility |= Q(organizer=user) | Q(bookings__user=user)
        return queryset.filter(visibility).distinct()

    @action(detail=True, methods=["post"])
    def publish(self, request: Request, pk: str | None = None) -> Response:
        return Response(
            self.serialize(
                transition_event(request.user, self.object(request, pk), Event.Status.PUBLISHED)
            )
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request: Request, pk: str | None = None) -> Response:
        return Response(
            self.serialize(
                transition_event(request.user, self.object(request, pk), Event.Status.CANCELLED)
            )
        )

    @action(detail=True, methods=["get"])
    def availability(self, request: Request, pk: str | None = None) -> Response:
        event = self.object(request, pk)
        return Response(
            {
                "capacity": event.capacity,
                "available": max(0, event.capacity - reserved_seats(event)),
            }
        )

    @action(detail=True, methods=["get"])
    def ratings(self, request: Request, pk: str | None = None) -> Response:
        event = self.object(request, pk)
        return Response(event.reviews.aggregate(average=Avg("rating"), count=Count("pk")))
