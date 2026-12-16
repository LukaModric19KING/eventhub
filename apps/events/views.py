from typing import Any

from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from django.db.models import F, Q, QuerySet

from apps.events.models import Event, Topic
from apps.events.permissions import EventPermission, TopicPermission
from apps.events.queries import event_catalog
from apps.events.serializers import (
    EventReadSerializer,
    EventWriteSerializer,
    TopicReadSerializer,
    TopicWriteSerializer,
)
from apps.events.services import save_event, save_topic, transition_event
from apps.filters import EventQuerySerializer, SearchQuerySerializer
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
        "topic": "topics__slug",
        "min_available": "available_seats__gte",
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
    # Availability changes as holds expire, without a database write or cache
    # invalidation. Recompute catalog aggregates on every read.
    cache_public = False

    def get_queryset(self) -> QuerySet[Event]:
        queryset = event_catalog()
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return queryset
        visibility = Q(status__in=[Event.Status.PUBLISHED, Event.Status.COMPLETED])
        if user.is_authenticated:
            visibility |= Q(organizer=user) | Q(bookings__user=user)
        return queryset.filter(visibility).distinct()

    def serialize(self, obj: Any, many: bool = False) -> Any:
        if not many and not hasattr(obj, "available_seats"):
            obj = self.get_queryset().get(pk=obj.pk)
        return super().serialize(obj, many=many)

    def filter_queryset(self, queryset: QuerySet, values: dict) -> QuerySet:
        queryset = super().filter_queryset(queryset, values)
        if values.get("ordering") == "-average_rating":
            queryset = queryset.order_by(F("average_rating").desc(nulls_last=True), "pk")
        return queryset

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
                "available": event.available_seats,
            }
        )

    @action(detail=True, methods=["get"])
    def ratings(self, request: Request, pk: str | None = None) -> Response:
        event = self.object(request, pk)
        return Response({"average": event.average_rating, "count": event.reviews_count})


class TopicViewSet(ResourceViewSet):
    permission_classes = [TopicPermission]
    read_serializer_class = TopicReadSerializer
    write_serializer_class = TopicWriteSerializer
    query_serializer_class = SearchQuerySerializer
    search_fields = ("slug", "name_en", "name_ru", "name_kk")
    save_service = staticmethod(save_topic)
    cache_public = True

    def get_queryset(self) -> QuerySet[Topic]:
        return Topic.objects.all()
