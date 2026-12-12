from redis.exceptions import RedisError

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from django.core.cache import cache
from django.db import transaction
from django.db.models.deletion import ProtectedError

from apps.cache import PUBLIC_TTL, invalidate_public, public_key
from apps.common import Conflict, find, validated
from apps.events.services import lock_event

PAGE_SIZE = 20


class ResourceViewSet(ViewSet):
    """Explicit CRUD methods on a plain DRF ViewSet, with app-specific services."""

    cache_public = False

    def serialize(self, obj, many: bool = False):
        return self.serializer_class(obj, many=many, context={"request": self.request}).data

    def object(self, request, pk):
        obj = find(self.get_queryset(), pk)
        self.check_object_permissions(request, obj)
        return obj

    def list(self, request) -> Response:
        key = None
        if self.cache_public and not request.user.is_authenticated:
            try:
                key = public_key(request, self.basename)
                data = cache.get(key)
                if data is not None:
                    return Response(data)
            except RedisError:
                key = None
        paginator = PageNumberPagination()
        paginator.page_size = PAGE_SIZE
        page = paginator.paginate_queryset(self.get_queryset(), request, view=self)
        response = paginator.get_paginated_response(self.serialize(page, many=True))
        if key:
            try:
                cache.set(key, response.data, PUBLIC_TTL)
            except RedisError:
                pass  # Public listing has explicit DB fallback.
        return response

    def retrieve(self, request, pk=None) -> Response:
        return Response(self.serialize(self.object(request, pk)))

    def create(self, request) -> Response:
        serializer = validated(
            self.serializer_class(data=request.data, context={"request": request})
        )
        obj = self.save_service(request.user, serializer.validated_data)
        return Response(self.serialize(obj), status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None) -> Response:
        obj = self.object(request, pk)
        serializer = validated(
            self.serializer_class(
                obj, data=request.data, partial=True, context={"request": request}
            )
        )
        obj = self.save_service(request.user, serializer.validated_data, instance=obj)
        return Response(self.serialize(obj))

    def update(self, request, pk=None) -> Response:
        obj = self.object(request, pk)
        serializer = validated(
            self.serializer_class(obj, data=request.data, context={"request": request})
        )
        obj = self.save_service(request.user, serializer.validated_data, instance=obj)
        return Response(self.serialize(obj))

    def destroy(self, request, pk=None) -> Response:
        from apps.bookings.models import Booking
        from apps.events.models import Event
        from apps.venues.models import Venue, VenueClosure

        obj = self.object(request, pk)
        try:
            with transaction.atomic():
                if isinstance(obj, Venue):
                    obj = Venue.objects.select_for_update().get(pk=obj.pk)
                elif isinstance(obj, VenueClosure):
                    Venue.objects.select_for_update().get(pk=obj.venue_id)
                    obj = VenueClosure.objects.select_for_update().get(pk=obj.pk)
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
