from rest_framework import serializers

from apps.auths.serializers import PublicUserSerializer
from apps.bookings.models import Booking
from apps.events.serializers import EventSummarySerializer


class BookingReadSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    user_detail = PublicUserSerializer(source="user", read_only=True)
    event_detail = EventSummarySerializer(source="event", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "event",
            "quantity",
            "status",
            "status_label",
            "created_at",
            "expires_at",
            "user_detail",
            "event_detail",
        ]
        read_only_fields = fields


class BookingWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["event", "quantity"]
        validators = []
