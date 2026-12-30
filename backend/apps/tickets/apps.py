from django.apps import AppConfig


class TicketsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tickets"
    label = "tickets"

    def ready(self) -> None:
        from apps.common.events import register
        from apps.orders.events import OrderRefunded
        from apps.payments.events import OrderPaid
        from apps.tickets.handlers import handle_order_paid, handle_order_refunded

        register(OrderPaid, handle_order_paid)
        register(OrderRefunded, handle_order_refunded)
