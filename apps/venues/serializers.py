from rest_framework import serializers

from apps.auths.serializers import PublicUserSerializer
from apps.serializers import LocalizedSerializer
from apps.venues.models import Venue, VenueClosure


class VenueReadSerializer(LocalizedSerializer):
    owner_detail = PublicUserSerializer(source="owner", read_only=True)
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
            "owner_detail",
        ]
        read_only_fields = fields


class VenueWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)

    class Meta:
        model = Venue
        fields = [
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


class VenueSummarySerializer(LocalizedSerializer):
    localized_fields = ("name",)

    class Meta:
        model = Venue
        fields = ["id", "name_en", "name_ru", "name_kk", "capacity"]
        read_only_fields = fields


class ClosureReadSerializer(LocalizedSerializer):
    venue_detail = VenueSummarySerializer(source="venue", read_only=True)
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
            "venue_detail",
        ]
        read_only_fields = fields


class ClosureWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = VenueClosure
        fields = ["venue", "starts_at", "ends_at", "reason_en", "reason_ru", "reason_kk"]
