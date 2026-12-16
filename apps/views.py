from typing import Any

from redis.exceptions import RedisError

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from django.core.cache import cache
from django.db import transaction
from django.db.models import Q, QuerySet
from django.db.models.deletion import ProtectedError

from apps.cache import PUBLIC_TTL, invalidate_public, public_key
from apps.common import Conflict, find, validated
from apps.events.services import lock_event
from apps.filters import CollectionQuerySerializer
from apps.pagination import EventHubPagination


class CollectionMixin:
    """Validate list parameters before applying them to an authorized queryset."""

    query_serializer_class = CollectionQuerySerializer
    filter_fields: dict[str, str] = {}
    search_fields: tuple[str, ...] = ()
    cache_public = False

    def filter_queryset(self, queryset: QuerySet, values: dict) -> QuerySet:
        for parameter, lookup in self.filter_fields.items():
            if parameter in values:
                queryset = queryset.filter(**{lookup: values[parameter]})
        if "search" in values:
            condition = Q()
            for field in self.search_fields:
                condition |= Q(**{f"{field}__icontains": values["search"]})
            queryset = queryset.filter(condition)
        if "ordering" in values:
            queryset = queryset.order_by(values["ordering"], "pk")
        return queryset

    def list(self, request: Request) -> Response:
        values = validated(self.query_serializer_class(data=request.query_params)).validated_data
        key = None
        if self.cache_public and not request.user.is_authenticated:
            try:
                key = public_key(request, self.basename)
                data = cache.get(key)
                if data is not None:
                    return Response(data)
            except RedisError:
                key = None
        paginator = EventHubPagination()
        queryset = self.filter_queryset(self.get_queryset(), values)
        page = paginator.paginate_queryset(queryset, request, view=self)
        response = paginator.get_paginated_response(self.serialize(page, many=True))
        if key:
            try:
                cache.set(key, response.data, PUBLIC_TTL)
            except RedisError:
                pass  # Public listing has explicit DB fallback.
        return response


class ResourceViewSet(CollectionMixin, ViewSet):
    """Explicit CRUD on a plain ViewSet, with separate input/output serializers."""

    def serialize(self, obj: Any, many: bool = False) -> Any:
        return self.read_serializer_class(obj, many=many, context={"request": self.request}).data

    def object(self, request: Request, pk: str | None) -> Any:
        obj = find(self.get_queryset(), pk)
        self.check_object_permissions(request, obj)
        return obj

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(self.serialize(self.object(request, pk)))

    def create(self, request: Request) -> Response:
        serializer = validated(
            self.write_serializer_class(data=request.data, context={"request": request})
        )
        obj = self.save_service(request.user, serializer.validated_data)
        return Response(self.serialize(obj), status=status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:
        obj = self.object(request, pk)
        serializer = validated(
            self.write_serializer_class(
                obj, data=request.data, partial=True, context={"request": request}
            )
        )
        obj = self.save_service(request.user, serializer.validated_data, instance=obj)
        return Response(self.serialize(obj))

    def update(self, request: Request, pk: str | None = None) -> Response:
        obj = self.object(request, pk)
        serializer = validated(
            self.write_serializer_class(obj, data=request.data, context={"request": request})
        )
        obj = self.save_service(request.user, serializer.validated_data, instance=obj)
        return Response(self.serialize(obj))

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        from apps.bookings.models import Booking
        from apps.events.models import Event, Topic
        from apps.venues.models import Venue, VenueClosure

        obj = self.object(request, pk)
        try:
            with transaction.atomic():
                if isinstance(obj, Venue):
                    obj = Venue.objects.select_for_update().get(pk=obj.pk)
                elif isinstance(obj, VenueClosure):
                    Venue.objects.select_for_update().get(pk=obj.venue_id)
                    obj = VenueClosure.objects.select_for_update().get(pk=obj.pk)
                elif isinstance(obj, Topic):
                    obj = find(Topic.objects.select_for_update(), obj.pk)
                    if obj.events.exists():
                        raise Conflict
                else:
                    event = lock_event(obj.pk if isinstance(obj, Event) else obj.event_id)
                    obj = (
                        event
                        if isinstance(obj, Event)
                        else type(obj).objects.select_for_update().get(pk=obj.pk)
                    )
                self.check_object_permissions(request, obj)
                if isinstance(obj, Booking):
                    if (
                        obj.status in [Booking.Status.PENDING, Booking.Status.CONFIRMED]
                        or obj.event.reviews.filter(author_id=obj.user_id).exists()
                    ):
                        raise Conflict
                if isinstance(obj, Event) and obj.status not in [
                    Event.Status.DRAFT,
                    Event.Status.CANCELLED,
                ]:
                    raise Conflict
                obj.delete()
                transaction.on_commit(invalidate_public)
        except ProtectedError as exc:
            raise Conflict from exc
        return Response(status=status.HTTP_204_NO_CONTENT)
