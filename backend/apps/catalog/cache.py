import uuid

from django.core.cache import cache

LIST_CACHE_PREFIX = "catalog:events:list"
DETAIL_CACHE_PREFIX = "catalog:events:detail"
LIST_VERSION_KEY = "catalog:events:list:version"
CACHE_TTL = 300


def _list_version() -> int:
    cache.add(LIST_VERSION_KEY, 1, timeout=None)
    return cache.get(LIST_VERSION_KEY)


def list_cache_key(params: str) -> str:
    return f"{LIST_CACHE_PREFIX}:{_list_version()}:{params}"


def detail_cache_key(event_id: uuid.UUID | str) -> str:
    return f"{DETAIL_CACHE_PREFIX}:{event_id}"


def invalidate_event_cache(event_id: uuid.UUID | str) -> None:
    cache.delete(detail_cache_key(event_id))
    # Bumping a version key invalidates every cached list page/filter combination at
    # once, without having to track or scan all the keys a given search could produce.
    cache.add(LIST_VERSION_KEY, 1, timeout=None)
    cache.incr(LIST_VERSION_KEY)
