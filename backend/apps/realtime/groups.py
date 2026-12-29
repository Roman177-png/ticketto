import uuid


def seat_map_group(event_id: uuid.UUID | str) -> str:
    return f"seatmap.{event_id}"


def waiting_room_group(event_id: uuid.UUID | str) -> str:
    return f"waitingroom.{event_id}"
