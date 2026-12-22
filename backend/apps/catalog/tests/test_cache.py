import uuid

from django.core.cache import cache

from apps.catalog.cache import detail_cache_key, invalidate_event_cache, list_cache_key


def test_invalidate_event_cache_bumps_the_list_version() -> None:
    cache.clear()
    key_before = list_cache_key("q=rock")

    invalidate_event_cache(uuid.uuid4())
    key_after = list_cache_key("q=rock")

    assert key_before != key_after


def test_invalidate_event_cache_deletes_the_detail_entry() -> None:
    cache.clear()
    event_id = uuid.uuid4()
    cache.set(detail_cache_key(event_id), {"name": "stale"}, timeout=60)

    invalidate_event_cache(event_id)

    assert cache.get(detail_cache_key(event_id)) is None
