from rest_framework import serializers

from apps.bookings.models import Booking


class BookingSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)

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
        ]
        read_only_fields = ["id", "user", "status", "status_label", "created_at", "expires_at"]
        validators = []
