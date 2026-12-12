from apps.reviews.models import Review
from apps.serializers import LocalizedSerializer


class ReviewSerializer(LocalizedSerializer):
    localized_fields = ("body",)

    class Meta:
        model = Review
        fields = ["id", "author", "event", "rating", "body_en", "body_ru", "body_kk", "created_at"]
        read_only_fields = ["id", "author", "created_at"]
        validators = []
