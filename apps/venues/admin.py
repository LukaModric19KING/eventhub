from django.contrib import admin

from apps.admin_common import SafeBusinessAdmin
from apps.venues.models import Venue, VenueClosure


@admin.register(Venue)
class VenueAdmin(SafeBusinessAdmin):
    list_display = ["name_en", "owner", "capacity", "is_active"]
    search_fields = ["name_en", "name_ru", "name_kk", "address"]
    list_filter = ["is_active"]
    list_select_related = ["owner"]


@admin.register(VenueClosure)
class VenueClosureAdmin(SafeBusinessAdmin):
    list_display = ["venue", "starts_at", "ends_at"]
    search_fields = ["reason_en", "venue__name_en"]
    list_filter = ["starts_at"]
    list_select_related = ["venue"]
