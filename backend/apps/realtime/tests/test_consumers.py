from decimal import Decimal

import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import assign_seats_to_tier, create_ticket_type
from apps.inventory.selectors import get_seat_hold_for_user
from apps.inventory.services import hold_seats, release_hold
from apps.venues.selectors import list_seats_for_venue
from apps.waitingroom.services import admit_next_batch, set_waiting_room_config
from config.asgi import application


def _seats(event: Event) -> list:
    return list(list_seats_for_venue(venue=event.venue))


@pytest.mark.django_db(transaction=True)
def test_connect_sends_the_current_seat_map(on_sale_event: Event) -> None:
    async def scenario() -> None:
        communicator = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        connected, _ = await communicator.connect()
        assert connected

        message = await communicator.receive_json_from()
        assert message["type"] == "seat.snapshot"
        assert len(message["seats"]) == 2
        assert {seat["status"] for seat in message["seats"]} == {"available"}

        await communicator.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_connect_sends_fee_inclusive_prices_as_strings(on_sale_event: Event) -> None:
    # Regression test: the snapshot used to crash the socket with "Decimal is not
    # JSON serializable" for any seat priced through a tier, because the fee fields
    # were left as Decimal while only the base price was stringified.
    tier = create_ticket_type(
        event=on_sale_event, name="GA", price=Money(Decimal("42.00"), "USD"), color="#112233"
    )
    assign_seats_to_tier(ticket_type=tier, seats=_seats(on_sale_event))

    async def scenario() -> None:
        communicator = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        connected, _ = await communicator.connect()
        assert connected

        message = await communicator.receive_json_from()
        seat = message["seats"][0]
        assert isinstance(seat["price_amount"], str)
        assert isinstance(seat["service_fee_amount"], str)
        assert isinstance(seat["total_price_amount"], str)

        await communicator.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_connect_to_an_unknown_event_closes_the_socket() -> None:
    async def scenario() -> None:
        communicator = WebsocketCommunicator(
            application, "/ws/events/00000000-0000-0000-0000-000000000000/seats/"
        )
        connected, close_code = await communicator.connect()
        assert connected is False
        assert close_code == 4404

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_holding_a_seat_broadcasts_to_every_connected_client(
    on_sale_event: Event, buyer: User
) -> None:
    seat = _seats(on_sale_event)[0]

    async def scenario() -> None:
        from channels.db import database_sync_to_async

        watcher_a = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        watcher_b = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        for watcher in (watcher_a, watcher_b):
            connected, _ = await watcher.connect()
            assert connected
            await watcher.receive_json_from()  # the initial snapshot

        await database_sync_to_async(hold_seats)(
            event=on_sale_event, user=buyer, seat_ids=[seat.id]
        )

        for watcher in (watcher_a, watcher_b):
            update = await watcher.receive_json_from()
            assert update == {
                "type": "seat.update",
                "seats": [{"seat_id": str(seat.id), "status": "held"}],
            }
            await watcher.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_releasing_a_hold_broadcasts_the_seat_as_available_again(
    on_sale_event: Event, buyer: User
) -> None:
    seat = _seats(on_sale_event)[0]
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seat.id])

    async def scenario() -> None:
        from channels.db import database_sync_to_async

        watcher = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        connected, _ = await watcher.connect()
        assert connected
        await watcher.receive_json_from()  # the initial snapshot (seat already held)

        def _release() -> None:
            release_hold(
                hold=get_seat_hold_for_user(event=on_sale_event, hold_id=hold.id, user=buyer),
                user=buyer,
            )

        await database_sync_to_async(_release)()

        update = await watcher.receive_json_from()
        assert update == {
            "type": "seat.update",
            "seats": [{"seat_id": str(seat.id), "status": "available"}],
        }
        await watcher.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_a_valid_access_token_attaches_the_user_to_the_scope(
    on_sale_event: Event, buyer: User
) -> None:
    token = str(AccessToken.for_user(buyer))

    async def scenario() -> None:
        communicator = WebsocketCommunicator(
            application, f"/ws/events/{on_sale_event.id}/seats/?token={token}"
        )
        connected, _ = await communicator.connect()
        assert connected
        assert communicator.scope["user"].id == buyer.id
        await communicator.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_a_missing_token_connects_as_anonymous(on_sale_event: Event) -> None:
    async def scenario() -> None:
        communicator = WebsocketCommunicator(application, f"/ws/events/{on_sale_event.id}/seats/")
        connected, _ = await communicator.connect()
        assert connected
        assert communicator.scope["user"].is_anonymous
        await communicator.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_waiting_room_rejects_an_anonymous_connection(on_sale_event: Event) -> None:
    async def scenario() -> None:
        communicator = WebsocketCommunicator(
            application, f"/ws/events/{on_sale_event.id}/waiting-room/"
        )
        connected, close_code = await communicator.connect()
        assert connected is False
        assert close_code == 4401

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_waiting_room_sends_the_initial_position(on_sale_event: Event, buyer: User) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    token = str(AccessToken.for_user(buyer))

    async def scenario() -> None:
        communicator = WebsocketCommunicator(
            application, f"/ws/events/{on_sale_event.id}/waiting-room/?token={token}"
        )
        connected, _ = await communicator.connect()
        assert connected

        message = await communicator.receive_json_from()
        assert message == {
            "type": "waitingroom.status",
            "status": "waiting",
            "position": 1,
            "eta_seconds": 1,
            "access_token": None,
        }
        await communicator.disconnect()

    async_to_sync(scenario)()


@pytest.mark.django_db(transaction=True)
def test_waiting_room_pushes_admission_to_the_connected_client(
    on_sale_event: Event, buyer: User
) -> None:
    from channels.db import database_sync_to_async

    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    token = str(AccessToken.for_user(buyer))

    async def scenario() -> None:
        communicator = WebsocketCommunicator(
            application, f"/ws/events/{on_sale_event.id}/waiting-room/?token={token}"
        )
        connected, _ = await communicator.connect()
        assert connected
        await communicator.receive_json_from()  # the initial position

        await database_sync_to_async(admit_next_batch)()

        message = await communicator.receive_json_from()
        assert message["status"] == "admitted"
        assert message["access_token"]
        await communicator.disconnect()

    async_to_sync(scenario)()
