from typing import Any

from unfold.admin import ModelAdmin

from django.db.models import QuerySet
from django.http import HttpRequest


class SafeBusinessAdmin(ModelAdmin):
    """Business writes use the transactional API; admin supports inspection."""

    list_per_page = 25

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def get_queryset(self, request: HttpRequest) -> QuerySet:
        return (
            super().get_queryset(request).select_related(*self.list_select_related)
            if self.list_select_related
            else super().get_queryset(request)
        )
