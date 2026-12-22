from apps.catalog.cache import invalidate_event_cache
from apps.events.events import EventCatalogChanged


def handle_event_catalog_changed(event: EventCatalogChanged) -> None:
    invalidate_event_cache(event.event_id)
