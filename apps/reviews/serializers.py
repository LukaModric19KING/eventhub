from rest_framework import serializers

from apps.auths.serializers import PublicUserSerializer
from apps.events.serializers import EventSummarySerializer
from apps.reviews.models import Review
from apps.serializers import LocalizedSerializer


class ReviewReadSerializer(LocalizedSerializer):
    author_detail = PublicUserSerializer(source="author", read_only=True)
    event_detail = EventSummarySerializer(source="event", read_only=True)
    localized_fields = ("body",)

    class Meta:
        model = Review
        fields = [
            "id",
            "author",
            "event",
            "rating",
            "body_en",
            "body_ru",
            "body_kk",
            "created_at",
            "author_detail",
            "event_detail",
        ]
        read_only_fields = fields


class ReviewWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["event", "rating", "body_en", "body_ru", "body_kk"]
        validators = []
