from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from apps.inventory.events import EventSeatsChanged
from apps.realtime.groups import seat_map_group, waiting_room_group
from apps.waitingroom.events import WaitingRoomAdvanced


def handle_event_seats_changed(event: EventSeatsChanged) -> None:
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    seats = [{"seat_id": str(seat.seat_id), "status": seat.status} for seat in event.seats]
    async_to_sync(channel_layer.group_send)(
        seat_map_group(event.event_id),
        {"type": "seat.update", "seats": seats},
    )


def handle_waiting_room_advanced(event: WaitingRoomAdvanced) -> None:
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        waiting_room_group(event.event_id),
        {"type": "waiting_room.advanced"},
    )
