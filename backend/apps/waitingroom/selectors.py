from apps.events.models import Event
from apps.waitingroom.models import WaitingRoomConfig


def get_config_for_event(*, event: Event) -> WaitingRoomConfig | None:
    return WaitingRoomConfig.objects.filter(event=event).first()


def list_enabled_configs() -> list[WaitingRoomConfig]:
    return list(WaitingRoomConfig.objects.filter(enabled=True).select_related("event"))
