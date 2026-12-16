from rest_framework.exceptions import PermissionDenied, ValidationError

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.cache import invalidate_public
from apps.common import assign, queue, save_clean
from apps.venues.models import Venue, VenueClosure


def save_venue(user: User, data: dict, instance: Venue | None = None) -> Venue:
    with transaction.atomic():
        obj = (
            Venue.objects.select_for_update().get(pk=instance.pk) if instance else Venue(owner=user)
        )
        save_clean(assign(obj, data))
        transaction.on_commit(invalidate_public)
        return obj


def save_closure(user: User, data: dict, instance: VenueClosure | None = None) -> VenueClosure:
    from apps.venues.tasks import notify_closure_created

    with transaction.atomic():
        venue = data.get("venue", instance.venue if instance else None)
        if instance and venue.pk != instance.venue_id:
            raise ValidationError(_("Venue cannot be changed."))
        venue = Venue.objects.select_for_update().get(pk=venue.pk)
        if venue.owner_id != user.pk and not user.is_staff:
            raise PermissionDenied
        obj = (
            VenueClosure.objects.select_for_update().get(pk=instance.pk)
            if instance
            else VenueClosure(venue=venue)
        )
        save_clean(assign(obj, data))
        queue(notify_closure_created, obj.pk)
        transaction.on_commit(invalidate_public)
        return obj
