import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.common.events import dispatch
from apps.common.exceptions import ConflictError, MaxTicketsExceededError, SeatUnavailableError
from apps.common.metrics import SEAT_HOLDS_ACTIVE
from apps.events.models import Event
from apps.inventory.events import EventSeatsChanged, SeatStatus
from apps.inventory.models import EventSeat, EventZoneInventory, SeatHold
from apps.venues.selectors import list_general_admission_zones_for_venue, list_seats_for_venue

DEFAULT_HOLD_MINUTES = 10


@dataclass(frozen=True, slots=True)
class EventInventorySummary:
    seats: int
    zones: int


@transaction.atomic
def generate_event_inventory(*, event: Event) -> EventInventorySummary:
    # Regenerating is a full replace, same as the venue layout import (ADR 0005):
    # the venue layout hasn't sold anything yet at this point in the event lifecycle,
    # so there is nothing to merge against.
    EventSeat.objects.filter(event=event).delete()
    EventZoneInventory.objects.filter(event=event).delete()

    seats = list(list_seats_for_venue(venue=event.venue))
    zones = list(list_general_admission_zones_for_venue(venue=event.venue))

    EventSeat.objects.bulk_create(EventSeat(event=event, seat=seat) for seat in seats)
    EventZoneInventory.objects.bulk_create(
        EventZoneInventory(event=event, zone=zone, capacity=zone.capacity) for zone in zones
    )

    return EventInventorySummary(seats=len(seats), zones=len(zones))


def _release_expired_holds_among(event_seats: list[EventSeat]) -> list[EventSeat]:
    """Flips any already-expired holds among the given, already-locked rows back to
    available. Must run inside the same transaction and after the rows were locked
    with select_for_update, so this is the only writer that can see them as stale."""
    now = timezone.now()
    stale = [
        event_seat
        for event_seat in event_seats
        if event_seat.status == EventSeat.Status.HELD
        and event_seat.hold is not None
        and event_seat.hold.expires_at <= now
    ]
    if not stale:
        return event_seats

    stale_hold_ids = {event_seat.hold_id for event_seat in stale if event_seat.hold_id is not None}
    SeatHold.objects.filter(id__in=stale_hold_ids).update(status=SeatHold.Status.EXPIRED)
    EventSeat.objects.filter(id__in=[event_seat.id for event_seat in stale]).update(
        status=EventSeat.Status.AVAILABLE, hold=None
    )
    for event_seat in stale:
        event_seat.status = EventSeat.Status.AVAILABLE
        event_seat.hold_id = None
    transaction.on_commit(lambda: SEAT_HOLDS_ACTIVE.dec(len(stale_hold_ids)))
    return event_seats


def _count_active_held_seats(*, event: Event, user: User) -> int:
    return EventSeat.objects.filter(
        event=event,
        status=EventSeat.Status.HELD,
        hold__user=user,
        hold__status=SeatHold.Status.ACTIVE,
        hold__expires_at__gt=timezone.now(),
    ).count()


@transaction.atomic
def hold_seats(
    *,
    event: Event,
    user: User,
    seat_ids: list[uuid.UUID],
    hold_minutes: int = DEFAULT_HOLD_MINUTES,
) -> SeatHold:
    # SELECT ... FOR UPDATE SKIP LOCKED: a seat someone else is mid-transaction with
    # simply drops out of this query instead of making us wait for their lock, so a
    # losing request fails fast rather than queueing behind the winner.
    event_seats = list(
        # of=("self",): the joined SeatHold row must not be locked too, since
        # Postgres refuses FOR UPDATE on the nullable side of an outer join.
        EventSeat.objects.select_for_update(skip_locked=True, of=("self",))
        .filter(event=event, seat_id__in=seat_ids)
        .select_related("hold")
    )
    if {event_seat.seat_id for event_seat in event_seats} != set(seat_ids):
        raise SeatUnavailableError("Some seats are currently unavailable.")

    event_seats = _release_expired_holds_among(event_seats)

    unavailable = [
        event_seat for event_seat in event_seats if event_seat.status != EventSeat.Status.AVAILABLE
    ]
    if unavailable:
        raise SeatUnavailableError("Some seats are already held or sold.")

    if event.max_tickets_per_person is not None:
        already_held = _count_active_held_seats(event=event, user=user)
        if already_held + len(seat_ids) > event.max_tickets_per_person:
            raise MaxTicketsExceededError(
                f"This event allows at most {event.max_tickets_per_person} tickets per person."
            )

    hold = SeatHold.objects.create(
        event=event,
        user=user,
        expires_at=timezone.now() + timedelta(minutes=hold_minutes),
    )
    EventSeat.objects.filter(id__in=[event_seat.id for event_seat in event_seats]).update(
        status=EventSeat.Status.HELD, hold=hold
    )
    transaction.on_commit(
        lambda: dispatch(
            EventSeatsChanged(
                event_id=event.id,
                seats=[
                    SeatStatus(seat_id=event_seat.seat_id, status=EventSeat.Status.HELD)
                    for event_seat in event_seats
                ],
            )
        )
    )
    transaction.on_commit(SEAT_HOLDS_ACTIVE.inc)
    return hold


@transaction.atomic
def extend_hold(
    *, hold: SeatHold, user: User, additional_minutes: int = DEFAULT_HOLD_MINUTES
) -> SeatHold:
    hold = SeatHold.objects.select_for_update().get(id=hold.id)
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")
    if hold.status != SeatHold.Status.ACTIVE or hold.expires_at <= timezone.now():
        raise ConflictError("This hold is no longer active.")

    hold.expires_at = timezone.now() + timedelta(minutes=additional_minutes)
    hold.save(update_fields=["expires_at"])
    return hold


@transaction.atomic
def release_hold(*, hold: SeatHold, user: User) -> SeatHold:
    hold = SeatHold.objects.select_for_update().get(id=hold.id)
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")

    if hold.status == SeatHold.Status.ACTIVE:
        seat_ids = list(EventSeat.objects.filter(hold=hold).values_list("seat_id", flat=True))
        hold.status = SeatHold.Status.RELEASED
        hold.save(update_fields=["status"])
        EventSeat.objects.filter(hold=hold).update(status=EventSeat.Status.AVAILABLE, hold=None)
        _dispatch_seats_changed_on_commit(event_id=hold.event_id, seat_ids=seat_ids)
        transaction.on_commit(SEAT_HOLDS_ACTIVE.dec)
    return hold


def release_expired_holds() -> int:
    """Celery-beat sweep: belt-and-braces cleanup for holds nobody happened to touch
    (hold_seats already lazily expires a hold the moment it blocks a new request)."""
    expired_ids = list(
        SeatHold.objects.filter(
            status=SeatHold.Status.ACTIVE, expires_at__lte=timezone.now()
        ).values_list("id", flat=True)
    )
    for hold_id in expired_ids:
        with transaction.atomic():
            hold = SeatHold.objects.select_for_update().filter(id=hold_id).first()
            if hold is None or hold.status != SeatHold.Status.ACTIVE:
                continue
            seat_ids = list(EventSeat.objects.filter(hold=hold).values_list("seat_id", flat=True))
            hold.status = SeatHold.Status.EXPIRED
            hold.save(update_fields=["status"])
            EventSeat.objects.filter(hold=hold).update(status=EventSeat.Status.AVAILABLE, hold=None)
            _dispatch_seats_changed_on_commit(event_id=hold.event_id, seat_ids=seat_ids)
            transaction.on_commit(SEAT_HOLDS_ACTIVE.dec)
    return len(expired_ids)


def _dispatch_seats_changed_on_commit(*, event_id: uuid.UUID, seat_ids: list[uuid.UUID]) -> None:
    def on_commit() -> None:
        dispatch(
            EventSeatsChanged(
                event_id=event_id,
                seats=[
                    SeatStatus(seat_id=seat_id, status=EventSeat.Status.AVAILABLE)
                    for seat_id in seat_ids
                ],
            )
        )

    transaction.on_commit(on_commit)
