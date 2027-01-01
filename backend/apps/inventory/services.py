import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from apps.accounts.models import User
from apps.common.events import dispatch
from apps.common.exceptions import (
    ConflictError,
    MaxTicketsExceededError,
    SeatUnavailableError,
    TicketsUnavailableError,
    ValidationError,
)
from apps.common.metrics import SEAT_HOLDS_ACTIVE
from apps.events.models import Event, TicketType
from apps.inventory.events import EventSeatsChanged, SeatStatus
from apps.inventory.models import EventSeat, GeneralAdmissionHold, SeatHold
from apps.orders.selectors import count_ticket_type_units_ordered_by_buyer
from apps.venues.selectors import list_seats_for_venue

DEFAULT_HOLD_MINUTES = 10


@dataclass(frozen=True, slots=True)
class EventInventorySummary:
    seats: int


@transaction.atomic
def generate_event_inventory(*, event: Event) -> EventInventorySummary:
    # Regenerating is a full replace, same as the venue layout import (ADR 0005):
    # the venue layout hasn't sold anything yet at this point in the event lifecycle,
    # so there is nothing to merge against.
    EventSeat.objects.filter(event=event).delete()

    seats = list(list_seats_for_venue(venue=event.venue))
    EventSeat.objects.bulk_create(EventSeat(event=event, seat=seat) for seat in seats)

    return EventInventorySummary(seats=len(seats))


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


def _release_expired_general_admission_holds_for(*, ticket_type: TicketType) -> TicketType:
    """Mirrors _release_expired_holds_among for the GA pool: reclaims capacity from
    holds nobody converted to an order before their timer ran out. Must run with
    ticket_type already locked by the caller, since it mutates held in place."""
    now = timezone.now()
    stale = list(
        GeneralAdmissionHold.objects.filter(
            ticket_type=ticket_type, status=GeneralAdmissionHold.Status.ACTIVE, expires_at__lte=now
        )
    )
    if not stale:
        return ticket_type

    reclaimed = sum(hold.quantity for hold in stale)
    GeneralAdmissionHold.objects.filter(id__in=[hold.id for hold in stale]).update(
        status=GeneralAdmissionHold.Status.EXPIRED
    )
    ticket_type.held -= reclaimed
    ticket_type.save(update_fields=["held"])
    return ticket_type


def _general_admission_units_held_by(*, ticket_type: TicketType, user: User) -> int:
    """Units this buyer already has a claim on for this ticket type: either booked
    into an order (pending, awaiting payment or paid) or still sitting in an active
    hold that hasn't become an order yet. Once a hold becomes an order it is only
    counted once, through the order side, even though the hold row itself stays
    ACTIVE (nothing here ever transitions it, same as the seated SeatHold flow)."""
    ordered = count_ticket_type_units_ordered_by_buyer(ticket_type=ticket_type, buyer=user)
    held = (
        GeneralAdmissionHold.objects.filter(
            ticket_type=ticket_type,
            user=user,
            status=GeneralAdmissionHold.Status.ACTIVE,
            expires_at__gt=timezone.now(),
            order__isnull=True,
        ).aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    return ordered + held


@transaction.atomic
def hold_general_admission(
    *,
    event: Event,
    ticket_type: TicketType,
    user: User,
    quantity: int,
    access_code: str = "",
    hold_minutes: int = DEFAULT_HOLD_MINUTES,
) -> GeneralAdmissionHold:
    if ticket_type.event_id != event.id:
        raise ValidationError("This ticket type does not belong to this event.")

    # Row lock serializes every concurrent buyer of this ticket type, so the
    # capacity/limit checks below can use a plain read-modify-write instead of a
    # conditional UPDATE: nobody else can be mid-transaction with this row.
    ticket_type = TicketType.objects.select_for_update().get(id=ticket_type.id)
    if not ticket_type.is_general_admission:
        raise ValidationError("This ticket type has no general admission pool.")

    now = timezone.now()
    if ticket_type.sales_start_at is not None and now < ticket_type.sales_start_at:
        raise ValidationError("This ticket type is not on sale yet.")
    if ticket_type.sales_end_at is not None and now > ticket_type.sales_end_at:
        raise ValidationError("Sales for this ticket type have ended.")

    if ticket_type.per_order_limit is not None and quantity > ticket_type.per_order_limit:
        raise MaxTicketsExceededError(
            f"This ticket type allows at most {ticket_type.per_order_limit} per order."
        )

    if ticket_type.visibility == TicketType.Visibility.HIDDEN:
        if not ticket_type.access_code or access_code.lower() != ticket_type.access_code.lower():
            raise ValidationError("This ticket type requires a valid access code.")

    if ticket_type.per_buyer_limit is not None:
        already_claimed = _general_admission_units_held_by(ticket_type=ticket_type, user=user)
        if already_claimed + quantity > ticket_type.per_buyer_limit:
            raise MaxTicketsExceededError(
                f"This ticket type allows at most {ticket_type.per_buyer_limit} per buyer."
            )

    ticket_type = _release_expired_general_admission_holds_for(ticket_type=ticket_type)

    assert ticket_type.capacity is not None
    remaining = ticket_type.capacity - ticket_type.sold - ticket_type.held
    if quantity > remaining:
        raise TicketsUnavailableError("Not enough tickets are left for this ticket type.")

    update_fields = ["held"]
    ticket_type.held += quantity
    is_hidden = ticket_type.visibility == TicketType.Visibility.HIDDEN
    if is_hidden and ticket_type.access_code_max_uses is not None:
        if ticket_type.access_code_used_count >= ticket_type.access_code_max_uses:
            raise ConflictError("This access code has reached its usage limit.")
        ticket_type.access_code_used_count += 1
        update_fields.append("access_code_used_count")
    ticket_type.save(update_fields=update_fields)

    hold = GeneralAdmissionHold.objects.create(
        event=event,
        ticket_type=ticket_type,
        user=user,
        quantity=quantity,
        expires_at=now + timedelta(minutes=hold_minutes),
    )
    return hold


@transaction.atomic
def extend_general_admission_hold(
    *, hold: GeneralAdmissionHold, user: User, additional_minutes: int = DEFAULT_HOLD_MINUTES
) -> GeneralAdmissionHold:
    hold = GeneralAdmissionHold.objects.select_for_update().get(id=hold.id)
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")
    if hold.status != GeneralAdmissionHold.Status.ACTIVE or hold.expires_at <= timezone.now():
        raise ConflictError("This hold is no longer active.")

    hold.expires_at = timezone.now() + timedelta(minutes=additional_minutes)
    hold.save(update_fields=["expires_at"])
    return hold


@transaction.atomic
def release_general_admission_hold(
    *, hold: GeneralAdmissionHold, user: User
) -> GeneralAdmissionHold:
    hold = GeneralAdmissionHold.objects.select_for_update().get(id=hold.id)
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")

    if hold.status == GeneralAdmissionHold.Status.ACTIVE:
        hold.status = GeneralAdmissionHold.Status.RELEASED
        hold.save(update_fields=["status"])
        TicketType.objects.filter(id=hold.ticket_type_id).update(held=F("held") - hold.quantity)
    return hold


def release_expired_general_admission_holds() -> int:
    """Celery-beat sweep, same belt-and-braces role as release_expired_holds."""
    expired_ids = list(
        GeneralAdmissionHold.objects.filter(
            status=GeneralAdmissionHold.Status.ACTIVE, expires_at__lte=timezone.now()
        ).values_list("id", flat=True)
    )
    for hold_id in expired_ids:
        with transaction.atomic():
            hold = GeneralAdmissionHold.objects.select_for_update().filter(id=hold_id).first()
            if hold is None or hold.status != GeneralAdmissionHold.Status.ACTIVE:
                continue
            hold.status = GeneralAdmissionHold.Status.EXPIRED
            hold.save(update_fields=["status"])
            TicketType.objects.filter(id=hold.ticket_type_id).update(held=F("held") - hold.quantity)
    return len(expired_ids)
