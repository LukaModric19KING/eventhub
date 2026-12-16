from rest_framework import serializers

from apps.auths.serializers import PublicUserSerializer
from apps.events.models import Event, Topic
from apps.serializers import LocalizedSerializer
from apps.venues.serializers import VenueSummarySerializer


class TopicReadSerializer(LocalizedSerializer):
    localized_fields = ("name",)

    class Meta:
        model = Topic
        fields = ["id", "slug", "name_en", "name_ru", "name_kk"]
        read_only_fields = fields


class TopicWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ["slug", "name_en", "name_ru", "name_kk"]


class EventReadSerializer(LocalizedSerializer):
    organizer_detail = PublicUserSerializer(source="organizer", read_only=True)
    venue_detail = VenueSummarySerializer(source="venue", read_only=True)
    topics = TopicReadSerializer(many=True, read_only=True)
    reserved_seats = serializers.IntegerField(read_only=True)
    available_seats = serializers.IntegerField(read_only=True)
    reviews_count = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True, allow_null=True)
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
            "topics",
            "reserved_seats",
            "available_seats",
            "reviews_count",
            "average_rating",
        ]
        read_only_fields = fields


class EventWriteSerializer(serializers.ModelSerializer):
    topics = serializers.PrimaryKeyRelatedField(
        queryset=Topic.objects.all(), many=True, required=False
    )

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
            "topics",
        ]


class EventSummarySerializer(LocalizedSerializer):
    localized_fields = ("title",)

    class Meta:
        model = Event
        fields = ["id", "title_en", "title_ru", "title_kk", "starts_at", "ends_at", "status"]
        read_only_fields = fields
