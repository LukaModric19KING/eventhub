from rest_framework.decorators import action
from rest_framework.response import Response

from apps.bookings.models import Booking
from apps.bookings.permissions import BookingPermission
from apps.bookings.serializers import BookingSerializer
from apps.bookings.services import save_booking, transition_booking
from apps.security import rate_limit
from apps.views import ResourceViewSet


class BookingViewSet(ResourceViewSet):
    permission_classes = [BookingPermission]
    serializer_class = BookingSerializer
    save_service = staticmethod(save_booking)

    def get_queryset(self):
        queryset = Booking.objects.select_related("user", "event")
        return queryset if self.request.user.is_staff else queryset.filter(user=self.request.user)

    @rate_limit(scope="user", limit=10, period=60)
    def create(self, request) -> Response:
        return super().create(request)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None) -> Response:
        return Response(
            self.serialize(
                transition_booking(request.user, self.object(request, pk), Booking.Status.CONFIRMED)
            )
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None) -> Response:
        return Response(
            self.serialize(
                transition_booking(request.user, self.object(request, pk), Booking.Status.CANCELLED)
            )
        )
