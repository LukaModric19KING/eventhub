from unfold.decorators import action

from rest_framework.exceptions import APIException

from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from apps.admin_common import SafeBusinessAdmin
from apps.events.models import Event, Topic
from apps.events.services import transition_event


@admin.register(Event)
class EventAdmin(SafeBusinessAdmin):
    list_display = ["title_en", "organizer", "venue", "status", "starts_at"]
    search_fields = ["title_en", "title_ru", "title_kk", "organizer__email"]
    list_filter = ["status", "starts_at"]
    list_select_related = ["venue", "organizer"]

    actions = ["publish_selected", "cancel_selected"]
    fieldsets = [
        (
            _("Event"),
            {
                "fields": [
                    "organizer",
                    "venue",
                    "topics",
                    "starts_at",
                    "ends_at",
                    "capacity",
                    "status",
                ]
            },
        ),
        (_("English"), {"fields": ["title_en", "description_en"], "classes": ["tab"]}),
        (_("Russian"), {"fields": ["title_ru", "description_ru"], "classes": ["tab"]}),
        (_("Kazakh"), {"fields": ["title_kk", "description_kk"], "classes": ["tab"]}),
    ]

    def has_transition_permission(self, request: HttpRequest) -> bool:
        return request.user.is_superuser and request.user.email_verified_at is not None

    def transition_selected(
        self, request: HttpRequest, queryset: QuerySet[Event], target: str
    ) -> None:
        for event in queryset:
            try:
                transition_event(request.user, event, target)
            except APIException as exc:
                self.message_user(request, str(exc.detail), level=messages.ERROR)

    @action(description=_("Publish selected"), permissions=["transition"])
    def publish_selected(self, request: HttpRequest, queryset: QuerySet[Event]) -> None:
        self.transition_selected(request, queryset, Event.Status.PUBLISHED)

    @action(description=_("Cancel selected"), permissions=["transition"])
    def cancel_selected(self, request: HttpRequest, queryset: QuerySet[Event]) -> None:
        self.transition_selected(request, queryset, Event.Status.CANCELLED)


@admin.register(Topic)
class TopicAdmin(SafeBusinessAdmin):
    list_display = ["slug", "name_en", "name_ru", "name_kk"]
    search_fields = ["slug", "name_en", "name_ru", "name_kk"]
    ordering = ["slug", "pk"]
    fieldsets = [
        (_("Topic"), {"fields": ["slug"]}),
        (_("English"), {"fields": ["name_en"], "classes": ["tab"]}),
        (_("Russian"), {"fields": ["name_ru"], "classes": ["tab"]}),
        (_("Kazakh"), {"fields": ["name_kk"], "classes": ["tab"]}),
    ]
