from rest_framework import serializers

from apps.serializers import LocalizedSerializer
from apps.venues.models import Venue, VenueClosure


class VenueSerializer(LocalizedSerializer):
    is_active = serializers.BooleanField(default=True)
    localized_fields = ("name", "description")

    class Meta:
        model = Venue
        fields = [
            "id",
            "owner",
            "name_en",
            "name_ru",
            "name_kk",
            "description_en",
            "description_ru",
            "description_kk",
            "address",
            "capacity",
            "is_active",
        ]
        read_only_fields = ["id", "owner"]


class ClosureSerializer(LocalizedSerializer):
    localized_fields = ("reason",)

    class Meta:
        model = VenueClosure
        fields = [
            "id",
            "venue",
            "starts_at",
            "ends_at",
            "reason_en",
            "reason_ru",
            "reason_kk",
            "reminder_sent_at",
        ]
        read_only_fields = ["id", "reminder_sent_at"]
