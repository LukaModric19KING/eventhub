from contextlib import suppress

from redis.exceptions import RedisError

from rest_framework_simplejwt.authentication import JWTAuthentication

from django.core.cache import cache
from django.utils import translation

LANGUAGE_CODES = {"EN": "en", "RU": "ru", "KZ": "kk"}
LANGUAGE_TTL = 300


def language_for(user) -> str:
    key = f"eventhub:lang:{user.pk}"
    code = None
    with suppress(RedisError):
        code = cache.get(key)
    if code not in LANGUAGE_CODES:
        code = user.preferred_language if user.preferred_language in LANGUAGE_CODES else "EN"
        with suppress(RedisError):
            cache.set(key, code, LANGUAGE_TTL)
    return LANGUAGE_CODES[code]


def invalidate_language(user_id: int) -> None:
    with suppress(RedisError):
        cache.delete(f"eventhub:lang:{user_id}")


def local_value(obj, field: str) -> str:
    language = (translation.get_language() or "en").split("-")[0]
    suffix = language if language in {"en", "ru", "kk"} else "en"
    return getattr(obj, f"{field}_{suffix}") or getattr(obj, f"{field}_en")


class LanguageMiddleware:
    def __init__(self, get_response) -> None:
        self.get_response = get_response

    def __call__(self, request):
        anonymous = translation.get_language_from_request(request)
        language = language_for(request.user) if request.user.is_authenticated else anonymous
        if language not in LANGUAGE_CODES.values():
            language = "en"
        try:
            translation.activate(language)
            response = self.get_response(request)
            response["Content-Language"] = translation.get_language() or "en"
            return response
        finally:
            translation.deactivate()


class LocalizedJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            translation.activate(language_for(result[0]))
        return result
