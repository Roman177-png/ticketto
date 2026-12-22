from django.apps import AppConfig


class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
    label = "catalog"

    def ready(self) -> None:
        from apps.catalog.handlers import handle_event_catalog_changed
        from apps.common.events import register
        from apps.events.events import EventCatalogChanged

        register(EventCatalogChanged, handle_event_catalog_changed)
