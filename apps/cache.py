import hashlib
from contextlib import suppress

from redis.exceptions import RedisError

from rest_framework.request import Request

from django.core.cache import cache
from django.utils import translation

PUBLIC_TTL = 120
GENERATION_KEY = "eventhub:public:generation"


def invalidate_public() -> None:
    # Generation changes avoid enumerating localized/query-dependent keys.
    import secrets

    with suppress(RedisError):
        cache.set(GENERATION_KEY, secrets.token_hex(12), timeout=None)


def public_key(request: Request, resource: str) -> str:
    generation = cache.get(GENERATION_KEY, "initial")
    query = request.query_params.urlencode()
    fingerprint = hashlib.sha256(query.encode()).hexdigest()
    return f"eventhub:public:{generation}:{resource}:{translation.get_language()}:{fingerprint}"
