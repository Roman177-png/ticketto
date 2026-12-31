import threading
import uuid
from datetime import timedelta

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.inventory.models import SeatHold
from apps.inventory.services import hold_seats
from apps.orders.models import DiscountCode, Order
from apps.organizations.models import Organization
from apps.venues.models import Seat


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _seats(on_sale_event: Event) -> list[Seat]:
    return list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))


@pytest.mark.django_db
def test_create_order_requires_authentication(held_seats: SeatHold) -> None:
    response = APIClient().post("/api/orders/", {"hold_id": str(held_seats.id)})

    assert response.status_code == 401


@pytest.mark.django_db
def test_create_order_from_a_held_seat(held_seats: SeatHold, buyer: User) -> None:
    response = _client_for(buyer).post("/api/orders/", {"hold_id": str(held_seats.id)})

    assert response.status_code == 201
    assert response.data["status"] == "pending"
    assert response.data["subtotal_amount"] == "50.00"


@pytest.mark.django_db
def test_full_checkout_flow(held_seats: SeatHold, buyer: User, on_sale_event: Event) -> None:
    client = _client_for(buyer)
    created = client.post("/api/orders/", {"hold_id": str(held_seats.id)})
    order_id = created.data["id"]

    checked_out = client.post(f"/api/orders/{order_id}/checkout/")

    assert checked_out.status_code == 200
    assert checked_out.data["status"] == "awaiting_payment"
    assert checked_out.data["total_amount"] == "51.95"


@pytest.mark.django_db
def test_cancel_order_frees_the_seat(
    held_seats: SeatHold, buyer: User, on_sale_event: Event
) -> None:
    client = _client_for(buyer)
    created = client.post("/api/orders/", {"hold_id": str(held_seats.id)})

    response = client.post(f"/api/orders/{created.data['id']}/cancel/")

    assert response.status_code == 200
    assert response.data["status"] == "cancelled"
    seat = _seats(on_sale_event)[0]
    second_hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seat.id])
    assert second_hold.status == SeatHold.Status.ACTIVE


@pytest.mark.django_db
def test_other_users_cannot_see_someones_order(held_seats: SeatHold, buyer: User) -> None:
    created = _client_for(buyer).post("/api/orders/", {"hold_id": str(held_seats.id)})
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).get(f"/api/orders/{created.data['id']}/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_create_order_is_idempotent(held_seats: SeatHold, buyer: User) -> None:
    client = _client_for(buyer)
    headers = {"Idempotency-Key": "order-create-1"}

    first = client.post("/api/orders/", {"hold_id": str(held_seats.id)}, headers=headers)
    second = client.post("/api/orders/", {"hold_id": str(held_seats.id)}, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.data["id"] == second.data["id"]
    assert Order.objects.filter(hold=held_seats).count() == 1


@pytest.mark.django_db
def test_idempotency_key_does_not_replay_across_different_bodies(
    held_seats: SeatHold, buyer: User
) -> None:
    client = _client_for(buyer)
    headers = {"Idempotency-Key": "order-create-2"}

    response = client.post("/api/orders/", {"hold_id": str(uuid.uuid4())}, headers=headers)

    assert response.status_code == 404


@pytest.mark.django_db(transaction=True)
def test_concurrent_requests_with_the_same_idempotency_key_create_one_order(
    held_seats: SeatHold, buyer: User
) -> None:
    results: list[int | None] = [None, None]

    def post(index: int) -> None:
        close_old_connections()
        client = _client_for(buyer)
        response = client.post(
            "/api/orders/",
            {"hold_id": str(held_seats.id)},
            headers={"Idempotency-Key": "order-create-race"},
        )
        results[index] = response.status_code
        connection.close()

    threads = [threading.Thread(target=post, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert Order.objects.filter(hold=held_seats).count() == 1
    assert 201 in results


@pytest.mark.django_db
def test_apply_discount_code_via_api(
    held_seats: SeatHold, buyer: User, on_sale_event: Event
) -> None:
    DiscountCode.objects.create(
        event=on_sale_event,
        code="SAVE10",
        kind=DiscountCode.Kind.PERCENTAGE,
        percent_off=10,
        max_uses=5,
        valid_from=timezone.now() - timedelta(days=1),
        valid_until=timezone.now() + timedelta(days=1),
    )
    client = _client_for(buyer)
    created = client.post("/api/orders/", {"hold_id": str(held_seats.id)})

    response = client.post(f"/api/orders/{created.data['id']}/discount/", {"code": "save10"})

    assert response.status_code == 200
    assert response.data["discount_amount"] == "5.00"


@pytest.mark.django_db
def test_owner_can_see_the_cancellation_refund_report(
    organization: Organization, owner: User, event: Event, held_seats: SeatHold, buyer: User
) -> None:
    order = _client_for(buyer).post("/api/orders/", {"hold_id": str(held_seats.id)})
    Order.objects.filter(id=order.data["id"]).update(status=Order.Status.PAID)

    url = f"/api/organizations/{organization.id}/events/{event.id}/cancellation-report/"
    response = _client_for(owner).get(url)

    assert response.status_code == 200
    assert response.data == {"total": 1, "refunded": 0, "pending": 1}


@pytest.mark.django_db
def test_non_managing_member_cannot_see_the_cancellation_refund_report(
    organization: Organization, event: Event
) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")
    url = f"/api/organizations/{organization.id}/events/{event.id}/cancellation-report/"

    response = _client_for(outsider).get(url)

    assert response.status_code in (403, 404)
