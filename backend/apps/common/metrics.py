from prometheus_client import Counter, Gauge

SEAT_HOLDS_ACTIVE = Gauge(
    "ticketo_seat_holds_active", "Seat holds currently occupying inventory."
)
TICKETS_ISSUED_TOTAL = Counter(
    "ticketo_tickets_issued_total", "Tickets issued across all paid orders."
)
WAITING_ROOM_QUEUE_LENGTH = Gauge(
    "ticketo_waiting_room_queue_length",
    "Users currently waiting in an event's virtual waiting room.",
    ["event_id"],
)
