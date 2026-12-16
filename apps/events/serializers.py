from rest_framework import serializers

from apps.auths.serializers import PublicUserSerializer
from apps.events.models import Event
from apps.serializers import LocalizedSerializer
from apps.venues.serializers import VenueSummarySerializer


class EventReadSerializer(LocalizedSerializer):
    organizer_detail = PublicUserSerializer(source="organizer", read_only=True)
    venue_detail = VenueSummarySerializer(source="venue", read_only=True)
    localized_fields = ("title", "description")

    class Meta:
        model = Event
        fields = [
            "id",
            "organizer",
            "venue",
            "title_en",
            "title_ru",
            "title_kk",
            "description_en",
            "description_ru",
            "description_kk",
            "starts_at",
            "ends_at",
            "capacity",
            "status",
            "organizer_detail",
            "venue_detail",
        ]
        read_only_fields = fields


class EventWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            "venue",
            "title_en",
            "title_ru",
            "title_kk",
            "description_en",
            "description_ru",
            "description_kk",
            "starts_at",
            "ends_at",
            "capacity",
        ]


class EventSummarySerializer(LocalizedSerializer):
    localized_fields = ("title",)

    class Meta:
        model = Event
        fields = ["id", "title_en", "title_ru", "title_kk", "starts_at", "ends_at", "status"]
        read_only_fields = fields
