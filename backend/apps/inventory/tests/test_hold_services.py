import threading
from datetime import timedelta

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError, MaxTicketsExceededError, SeatUnavailableError
from apps.events.models import Event
from apps.inventory.models import EventSeat, SeatHold
from apps.inventory.services import (
    extend_hold,
    hold_seats,
    release_expired_holds,
    release_hold,
)
from apps.venues.models import Seat


def _seats(on_sale_event: Event) -> list[Seat]:
    return list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))


@pytest.mark.django_db
def test_hold_seats_marks_them_held(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)

    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])

    assert hold.status == SeatHold.Status.ACTIVE
    event_seat = EventSeat.objects.get(event=on_sale_event, seat=seats[0])
    assert event_seat.status == EventSeat.Status.HELD
    assert event_seat.hold_id == hold.id


@pytest.mark.django_db
def test_hold_seats_is_all_or_nothing(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")
    hold_seats(event=on_sale_event, user=other_buyer, seat_ids=[seats[0].id])

    with pytest.raises(SeatUnavailableError):
        hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id, seats[1].id])

    assert EventSeat.objects.get(event=on_sale_event, seat=seats[1]).status == (
        EventSeat.Status.AVAILABLE
    )


@pytest.mark.django_db
def test_hold_seats_enforces_max_tickets_per_person(on_sale_event: Event, buyer: User) -> None:
    on_sale_event.max_tickets_per_person = 1
    on_sale_event.save(update_fields=["max_tickets_per_person"])
    seats = _seats(on_sale_event)
    hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])

    with pytest.raises(MaxTicketsExceededError):
        hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[1].id])


@pytest.mark.django_db
def test_hold_seats_treats_expired_holds_as_free(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")
    stale_hold = hold_seats(event=on_sale_event, user=other_buyer, seat_ids=[seats[0].id])
    SeatHold.objects.filter(id=stale_hold.id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )

    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])

    assert hold.status == SeatHold.Status.ACTIVE
    assert SeatHold.objects.get(id=stale_hold.id).status == SeatHold.Status.EXPIRED


@pytest.mark.django_db
def test_extend_hold_rejects_another_users_hold(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")

    with pytest.raises(ConflictError):
        extend_hold(hold=hold, user=other_buyer)


@pytest.mark.django_db
def test_extend_hold_pushes_back_expiry(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
    original_expiry = hold.expires_at

    extended = extend_hold(hold=hold, user=buyer)

    assert extended.expires_at > original_expiry


@pytest.mark.django_db
def test_release_hold_frees_the_seats(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])

    release_hold(hold=hold, user=buyer)

    assert SeatHold.objects.get(id=hold.id).status == SeatHold.Status.RELEASED
    assert EventSeat.objects.get(event=on_sale_event, seat=seats[0]).status == (
        EventSeat.Status.AVAILABLE
    )


@pytest.mark.django_db
def test_release_expired_holds_sweeps_stale_holds(on_sale_event: Event, buyer: User) -> None:
    seats = _seats(on_sale_event)
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
    SeatHold.objects.filter(id=hold.id).update(expires_at=timezone.now() - timedelta(minutes=1))

    released = release_expired_holds()

    assert released == 1
    assert SeatHold.objects.get(id=hold.id).status == SeatHold.Status.EXPIRED
    assert EventSeat.objects.get(event=on_sale_event, seat=seats[0]).status == (
        EventSeat.Status.AVAILABLE
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("run", range(10))
def test_hold_seats_under_contention_exactly_one_succeeds(on_sale_event: Event, run: int) -> None:
    seat = _seats(on_sale_event)[0]
    users = [
        register_user(email=f"buyer{run}-{i}@example.com", password="a-strong-password-1")
        for i in range(50)
    ]
    results: list[str | None] = [None] * 50

    def attempt(index: int, user: User) -> None:
        close_old_connections()
        try:
            hold_seats(event=on_sale_event, user=user, seat_ids=[seat.id])
            results[index] = "success"
        except SeatUnavailableError:
            results[index] = "unavailable"
        finally:
            connection.close()

    threads = [threading.Thread(target=attempt, args=(i, users[i])) for i in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count("success") == 1
    assert results.count("unavailable") == 49
