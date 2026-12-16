from typing import Any

from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import BooleanRadioFilter
from unfold.decorators import action, display
from unfold.forms import AdminPasswordChangeForm

from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, QuerySet
from django.forms import ModelForm
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from apps.auths.forms import ChangeUserForm, CreateUserForm
from apps.auths.models import User
from apps.i18n import invalidate_language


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
            _("Personal info"),
            {
                "fields": ["email", "first_name", "last_name", "password", "preferred_language"],
                "classes": ["tab"],
            },
        ),
        (
            _("Permissions"),
            {
                "fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"],
                "classes": ["tab"],
            },
        ),
        (
            _("Important dates"),
            {"fields": ["last_login", "created_at", "email_verified_at"], "classes": ["tab"]},
        ),
    ]
    add_fieldsets = [
        (None, {"fields": ["email", "first_name", "last_name", "password1", "password2"]})
    ]
    readonly_fields = ["last_login", "created_at", "email_verified_at"]
    actions = ["activate", "deactivate"]

    def save_model(self, request: HttpRequest, obj: User, form: ModelForm, change: bool) -> None:
        with transaction.atomic():
            superusers = list(
                User.objects.select_for_update().filter(is_superuser=True).order_by("pk")
            )
            if len(superusers) == 1 and superusers[0].pk == obj.pk:
                if not (obj.is_superuser and obj.is_staff and obj.is_active):
                    raise PermissionDenied(
                        _("The last superuser cannot be demoted or deactivated.")
                    )
            super().save_model(request, obj, form, change)
            transaction.on_commit(lambda: invalidate_language(obj.pk))

    def has_delete_permission(self, request: HttpRequest, obj: User | None = None) -> bool:
        return super().has_delete_permission(request, obj) and not (obj and obj.is_superuser)

    def delete_model(self, request: HttpRequest, obj: User) -> None:
        if obj.is_superuser:
            raise PermissionDenied(_("Superusers cannot be deleted in admin."))
        super().delete_model(request, obj)

    def delete_queryset(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        if queryset.filter(is_superuser=True).exists():
            raise PermissionDenied(_("Superusers cannot be deleted in admin."))
        super().delete_queryset(request, queryset)

    def get_queryset(self, request: HttpRequest) -> QuerySet[User]:
        return super().get_queryset(request).annotate(total_posts=Count("events", distinct=True))

    @display(description=_("User"), header=True)
    def identity(self, obj: User) -> list[Any]:
        return [obj.get_full_name(), obj.email, f"{obj.first_name[:1]}{obj.last_name[:1]}"]

    @display(description=_("Active"), label={True: "success", False: "danger"})
    def active_label(self, obj: User) -> tuple[bool, str]:
        return obj.is_active, _("Active") if obj.is_active else _("Inactive")

    @display(description=_("Staff"), label={True: "info", False: "warning"})
    def staff_label(self, obj: User) -> tuple[bool, str]:
        return obj.is_staff, _("Staff") if obj.is_staff else _("Member")

    @display(description=_("Events"), ordering="total_posts")
    def post_count(self, obj: User) -> int:
        return obj.total_posts

    @action(description=_("Activate"))
    def activate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        queryset.update(is_active=True)

    @action(description=_("Deactivate"))
    def deactivate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        queryset.exclude(pk=request.user.pk).filter(is_superuser=False).update(is_active=False)


admin.site.unregister(Group)


@admin.register(Group)
class UnfoldGroupAdmin(GroupAdmin, ModelAdmin):
    pass
