from collections.abc import Callable
from functools import wraps
from typing import Any

from django.core.cache import cache
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.exceptions import ConflictError

IDEMPOTENCY_HEADER = "Idempotency-Key"
_LOCK_TIMEOUT = 30
_RESPONSE_TIMEOUT = 60 * 60 * 24
_IN_PROGRESS = "in-progress"


def _cache_key(*, request: Request, key: str) -> str:
    user_id = request.user.id if request.user.is_authenticated else "anonymous"
    return f"idempotency:{user_id}:{request.method}:{request.path}:{key}"


def idempotent(view_method: Callable[..., Response]) -> Callable[..., Response]:
    """Replays the stored response for a POST sent twice with the same Idempotency-Key.

    cache.add is atomic at the Redis level, so two requests racing on the same key
    can't both slip past the lock and run the view body twice.
    """

    @wraps(view_method)
    def wrapper(self: Any, request: Request, *args: Any, **kwargs: Any) -> Response:
        key = request.headers.get(IDEMPOTENCY_HEADER)
        if not key:
            return view_method(self, request, *args, **kwargs)

        cache_key = _cache_key(request=request, key=key)
        cached = cache.get(cache_key)
        if cached is not None:
            if cached == _IN_PROGRESS:
                raise ConflictError("A request with this idempotency key is already in progress.")
            return Response(cached["body"], status=cached["status"])

        acquired = cache.add(cache_key, _IN_PROGRESS, timeout=_LOCK_TIMEOUT)
        if not acquired:
            cached = cache.get(cache_key)
            if cached is None or cached == _IN_PROGRESS:
                raise ConflictError("A request with this idempotency key is already in progress.")
            return Response(cached["body"], status=cached["status"])

        try:
            response = view_method(self, request, *args, **kwargs)
        except Exception:
            cache.delete(cache_key)
            raise

        cache.set(
            cache_key,
            {"status": response.status_code, "body": response.data},
            timeout=_RESPONSE_TIMEOUT,
        )
        return response

    return wrapper
