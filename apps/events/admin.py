from django.contrib import admin

from apps.admin_common import SafeBusinessAdmin
from apps.events.models import Event


@admin.register(Event)
class EventAdmin(SafeBusinessAdmin):
    list_display = ["title_en", "organizer", "venue", "status", "starts_at"]
    search_fields = ["title_en", "title_ru", "title_kk", "organizer__email"]
    list_filter = ["status", "starts_at"]
    list_select_related = ["venue", "organizer"]
