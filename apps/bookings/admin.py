from django.contrib import admin

from apps.admin_common import SafeBusinessAdmin
from apps.bookings.models import Booking


@admin.register(Booking)
class BookingAdmin(SafeBusinessAdmin):
    list_display = ["user", "event", "quantity", "status", "expires_at"]
    search_fields = ["user__email", "event__title_en"]
    list_filter = ["status", "created_at"]
    list_select_related = ["user", "event"]
