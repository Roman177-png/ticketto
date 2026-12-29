from django.apps import AppConfig


class RealtimeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.realtime"
    label = "realtime"

    def ready(self) -> None:
        from apps.common.events import register
        from apps.inventory.events import EventSeatsChanged
        from apps.realtime.handlers import handle_event_seats_changed, handle_waiting_room_advanced
        from apps.waitingroom.events import WaitingRoomAdvanced

        register(EventSeatsChanged, handle_event_seats_changed)
        register(WaitingRoomAdvanced, handle_waiting_room_advanced)
