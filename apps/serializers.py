from rest_framework import serializers

from django.db.models import Model

from apps.i18n import local_value


class LocalizedSerializer(serializers.ModelSerializer):
    localized_fields: tuple[str, ...] = ()

    def to_representation(self, instance: Model) -> dict:
        data = super().to_representation(instance)
        if hasattr(instance, "get_status_display"):
            data["status_label"] = instance.get_status_display()
        request = self.context.get("request")
        owner_id = getattr(
            instance,
            "owner_id",
            getattr(instance, "organizer_id", getattr(instance, "author_id", None)),
        )
        if owner_id is None and hasattr(instance, "venue"):
            owner_id = instance.venue.owner_id
        editor = (
            request
            and request.user.is_authenticated
            and (request.user.is_staff or request.user.pk == owner_id)
        )
        for field in self.localized_fields:
            data[field] = local_value(instance, field)
            if not editor:
                for code in ["en", "ru", "kk"]:
                    data.pop(f"{field}_{code}", None)
        return data
