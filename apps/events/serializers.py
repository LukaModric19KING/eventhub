from apps.events.models import Event
from apps.serializers import LocalizedSerializer


class EventSerializer(LocalizedSerializer):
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
        ]
        read_only_fields = ["id", "organizer", "status"]
