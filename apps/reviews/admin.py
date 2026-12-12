from django.contrib import admin

from apps.admin_common import SafeBusinessAdmin
from apps.reviews.models import Review


@admin.register(Review)
class ReviewAdmin(SafeBusinessAdmin):
    list_display = ["author", "event", "rating", "created_at"]
    search_fields = ["body_en", "body_ru", "body_kk", "event__title_en"]
    list_filter = ["rating", "created_at"]
    list_select_related = ["author", "event"]
