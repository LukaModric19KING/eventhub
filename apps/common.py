from typing import Any

from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.serializers import Serializer

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

MAX_PK = 2**63 - 1


class Conflict(APIException):
    status_code = 409
    default_detail = _("Operation conflicts with current state.")
    default_code = "conflict"


class Unavailable(APIException):
    status_code = 503
    default_detail = _("Service temporarily unavailable.")
    default_code = "unavailable"


def find(queryset: Any, pk: Any) -> Any:
    try:
        value = int(pk)
    except (ValueError, TypeError):
        raise NotFound from None
    if value < 1 or value > MAX_PK:
        raise NotFound
    obj = queryset.filter(pk=value).first()
    if obj is None:
        raise NotFound
    return obj


def validated(serializer: Serializer) -> Serializer:
    serializer.is_valid(raise_exception=True)
    return serializer


def save_clean(obj: Any) -> Any:
    try:
        obj.full_clean()
        obj.save()
    except DjangoValidationError as exc:
        raise ValidationError(
            exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        ) from exc
    except IntegrityError as exc:
        raise Conflict from exc
    return obj


def queue(task: Any, *args: Any) -> None:
    def deliver() -> None:
        try:
            task.delay(*args)
        except (RedisError, OperationalError) as exc:
            raise Unavailable(
                _("Saved successfully; notification queue is unavailable. Do not repeat the write.")
            ) from exc

    transaction.on_commit(deliver)


def assign(obj: Any, data: dict) -> Any:
    for key, value in data.items():
        setattr(obj, key, value)
    return obj
