from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.orders"
    label = "orders"

    def ready(self) -> None:
        from apps.common.events import register
        from apps.events.events import EventCancelled
        from apps.orders.handlers import handle_event_cancelled

        register(EventCancelled, handle_event_cancelled)
