from typing import Any

from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import BooleanRadioFilter
from unfold.decorators import action, display
from unfold.forms import AdminPasswordChangeForm

from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.db.models import Count, QuerySet
from django.http import HttpRequest

from apps.auths.forms import ChangeUserForm, CreateUserForm
from apps.auths.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = ChangeUserForm
    add_form = CreateUserForm
    change_password_form = AdminPasswordChangeForm
    list_display = ["identity", "active_label", "staff_label", "post_count"]
    list_filter = [("is_active", BooleanRadioFilter), ("is_staff", BooleanRadioFilter)]
    search_fields = ["email", "first_name", "last_name"]
    ordering = ["email"]
    fieldsets = [
        (
            "Personal info",
            {
                "fields": ["email", "first_name", "last_name", "password", "preferred_language"],
                "classes": ["tab"],
            },
        ),
        (
            "Permissions",
            {
                "fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"],
                "classes": ["tab"],
            },
        ),
        (
            "Important dates",
            {"fields": ["last_login", "created_at", "email_verified_at"], "classes": ["tab"]},
        ),
    ]
    add_fieldsets = [
        (None, {"fields": ["email", "first_name", "last_name", "password1", "password2"]})
    ]
    readonly_fields = ["last_login", "created_at", "email_verified_at"]
    actions = ["activate", "deactivate"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[User]:
        return super().get_queryset(request).annotate(total_posts=Count("events", distinct=True))

    @display(description="User", header=True)
    def identity(self, obj: User) -> list[Any]:
        return [obj.get_full_name(), obj.email, f"{obj.first_name[:1]}{obj.last_name[:1]}"]

    @display(description="Active", label={True: "success", False: "danger"})
    def active_label(self, obj: User) -> tuple[bool, str]:
        return obj.is_active, "Active" if obj.is_active else "Inactive"

    @display(description="Staff", label={True: "info", False: "warning"})
    def staff_label(self, obj: User) -> tuple[bool, str]:
        return obj.is_staff, "Staff" if obj.is_staff else "Member"

    @display(description="Events", ordering="total_posts")
    def post_count(self, obj: User) -> int:
        return obj.total_posts

    @action(description="Activate")
    def activate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        queryset.update(is_active=True)

    @action(description="Deactivate")
    def deactivate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        queryset.exclude(pk=request.user.pk).filter(is_superuser=False).update(is_active=False)


admin.site.unregister(Group)


@admin.register(Group)
class UnfoldGroupAdmin(GroupAdmin, ModelAdmin):
    pass
