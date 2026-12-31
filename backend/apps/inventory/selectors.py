import uuid

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.billing.selectors import get_fee_settings
from apps.billing.services import calculate_service_fee
from apps.common.exceptions import NotFoundError
from apps.common.money import Money
from apps.events.models import Event, PriceAssignment
from apps.inventory.models import EventSeat, EventZoneInventory, SeatHold


def list_event_seats(*, event: Event) -> QuerySet[EventSeat]:
    return EventSeat.objects.filter(event=event)


def list_event_zone_inventories(*, event: Event) -> QuerySet[EventZoneInventory]:
    return EventZoneInventory.objects.filter(event=event)


def get_inventory_summary(*, event: Event) -> dict[str, int]:
    seats = list_event_seats(event=event)
    zones = list(list_event_zone_inventories(event=event))
    return {
        "seats_total": seats.count(),
        "seats_available": seats.filter(status=EventSeat.Status.AVAILABLE).count(),
        "zones_total": len(zones),
        "zone_capacity_total": sum(zone.capacity for zone in zones),
        "zone_sold_total": sum(zone.sold for zone in zones),
    }


def get_seat_hold_for_user(*, event: Event, hold_id: uuid.UUID | str, user: User) -> SeatHold:
    hold = SeatHold.objects.filter(event=event, id=hold_id, user=user).first()
    if hold is None:
        raise NotFoundError("Seat hold not found.")
    return hold


def get_seat_hold_for_user_by_id(*, hold_id: uuid.UUID | str, user: User) -> SeatHold:
    hold = SeatHold.objects.filter(id=hold_id, user=user).select_related("event").first()
    if hold is None:
        raise NotFoundError("Seat hold not found.")
    return hold


def list_seat_ids_for_hold(*, hold: SeatHold) -> list[uuid.UUID]:
    return list(EventSeat.objects.filter(hold=hold).values_list("seat_id", flat=True))


def list_public_seat_map(*, event: Event) -> list[dict]:
    event_seats = EventSeat.objects.filter(event=event).select_related("seat__row__section")
    assignment_by_seat_id = {
        assignment.seat_id: assignment
        for assignment in PriceAssignment.objects.filter(
            event=event, seat_id__isnull=False
        ).select_related("price_tier")
    }

    fee_settings = get_fee_settings()
    entries = []
    for event_seat in event_seats:
        seat = event_seat.seat
        assignment = assignment_by_seat_id.get(seat.id)
        tier = assignment.price_tier if assignment else None
        service_fee_amount = None
        total_price_amount = None
        if tier is not None:
            fee = calculate_service_fee(
                net_subtotal=Money(tier.price_amount, tier.price_currency),
                ticket_count=1,
                settings_row=fee_settings,
            )
            service_fee_amount = fee.total.amount
            total_price_amount = tier.price_amount + fee.total.amount
        entries.append(
            {
                "seat_id": seat.id,
                "x": seat.x,
                "y": seat.y,
                "label": seat.label,
                "row_name": seat.row.name,
                "section_name": seat.row.section.name,
                "status": event_seat.status,
                "price_tier_id": tier.id if tier else None,
                "price_tier_name": tier.name if tier else None,
                "price_tier_color": tier.color if tier else None,
                "price_amount": tier.price_amount if tier else None,
                "price_currency": tier.price_currency if tier else None,
                "service_fee_amount": service_fee_amount,
                "total_price_amount": total_price_amount,
            }
        )
    return entries
