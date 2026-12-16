import hashlib
import secrets
from functools import wraps
from typing import Any, Callable

from redis import Redis
from redis.exceptions import RedisError

from rest_framework.exceptions import NotAuthenticated, Throttled, ValidationError
from rest_framework.request import Request

from django.conf import settings
from django.utils.translation import gettext_lazy as _

from apps.common import Unavailable

TOKEN_TTL = 900
RATE_LUA = """
local count=redis.call('INCR',KEYS[1])
if count==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end
return {count,redis.call('TTL',KEYS[1])}
"""
CONSUME_LUA = """
local value=redis.call('GET',KEYS[1])
if value then redis.call('DEL',KEYS[1]) end
return value
"""


def redis_client() -> Redis:
    return Redis.from_url(
        settings.SECURITY_REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def rate_limit(
    *, scope: str, limit: int, period: int
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Atomic fixed-window limit; period is seconds (1=second, 60=minute)."""
    if (
        scope not in {"user", "ip", "user_or_ip"}
        or not isinstance(limit, int)
        or not isinstance(period, int)
        or limit < 1
        or period < 1
    ):
        raise ValueError("Invalid rate limit configuration.")

    def decorate(function: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(function)
        def wrapped(view: Any, request: Request, *args: Any, **kwargs: Any) -> Any:
            authenticated = request.user.is_authenticated
            if scope == "user" and not authenticated:
                raise NotAuthenticated
            identity = (
                f"user:{request.user.pk}"
                if scope != "ip" and authenticated
                else "ip:" + request.META.get("REMOTE_ADDR", "unknown")
            )
            key = f"eventhub:rate:{function.__module__}.{function.__qualname__}:{digest(identity)}"
            try:
                count, ttl = redis_client().eval(RATE_LUA, 1, key, period)
            except RedisError as exc:
                raise Unavailable from exc
            if count > limit:
                raise Throttled(wait=max(ttl, 1))
            return function(view, request, *args, **kwargs)

        return wrapped

    return decorate


def issue_verification(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    try:
        redis_client().set("eventhub:verify:" + digest(token), str(user_id), ex=TOKEN_TTL)
    except RedisError as exc:
        raise Unavailable from exc
    return token


def consume_verification(token: str) -> int:
    if not isinstance(token, str) or not token or len(token) > 256:
        raise ValidationError(_("Invalid or expired verification token."))
    try:
        value = redis_client().eval(CONSUME_LUA, 1, "eventhub:verify:" + digest(token))
    except RedisError as exc:
        raise Unavailable from exc
    if value is None:
        raise ValidationError(_("Invalid or expired verification token."))
    return int(value)
