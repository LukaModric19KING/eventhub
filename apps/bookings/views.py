from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from django.db.models import QuerySet

from apps.bookings.models import Booking
from apps.bookings.permissions import BookingPermission
from apps.bookings.serializers import BookingReadSerializer, BookingWriteSerializer
from apps.bookings.services import save_booking, transition_booking
from apps.filters import BookingQuerySerializer
from apps.security import rate_limit
from apps.views import ResourceViewSet


class BookingViewSet(ResourceViewSet):
    permission_classes = [BookingPermission]
    read_serializer_class = BookingReadSerializer
    write_serializer_class = BookingWriteSerializer
    query_serializer_class = BookingQuerySerializer
    filter_fields = {"event": "event_id", "status": "status"}
    save_service = staticmethod(save_booking)

    def get_queryset(self) -> QuerySet[Booking]:
        queryset = Booking.objects.select_related("user", "event")
        return queryset if self.request.user.is_staff else queryset.filter(user=self.request.user)

    @rate_limit(scope="user", limit=10, period=60)
    def create(self, request: Request) -> Response:
        return super().create(request)

    @action(detail=True, methods=["post"])
    def confirm(self, request: Request, pk: str | None = None) -> Response:
        return Response(
            self.serialize(
                transition_booking(request.user, self.object(request, pk), Booking.Status.CONFIRMED)
            )
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request: Request, pk: str | None = None) -> Response:
        return Response(
            self.serialize(
                transition_booking(request.user, self.object(request, pk), Booking.Status.CANCELLED)
            )
        )
