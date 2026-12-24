import uuid


def seat_map_group(event_id: uuid.UUID | str) -> str:
    return f"seatmap.{event_id}"
