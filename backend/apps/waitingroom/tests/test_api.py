import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.events.models import Event
from apps.organizations.models import Organization
from apps.waitingroom.services import join_queue, set_waiting_room_config


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _config_url(organization: Organization, event: Event) -> str:
    return f"/api/organizations/{organization.id}/events/{event.id}/waiting-room/"


def _queue_url(event: Event) -> str:
    return f"/api/events/{event.id}/waiting-room/"


@pytest.mark.django_db
def test_config_requires_authentication(organization: Organization, on_sale_event: Event) -> None:
    response = APIClient().get(_config_url(organization, on_sale_event))

    assert response.status_code == 401


@pytest.mark.django_db
def test_config_defaults_to_disabled(
    organization: Organization, on_sale_event: Event, owner: User
) -> None:
    response = _client_for(owner).get(_config_url(organization, on_sale_event))

    assert response.status_code == 200
    assert response.data == {"enabled": False, "admit_rate_per_minute": 60}


@pytest.mark.django_db
def test_only_managers_can_update_the_config(
    organization: Organization, on_sale_event: Event, buyer: User
) -> None:
    from apps.organizations.models import Membership

    Membership.objects.create(organization=organization, user=buyer, role=Membership.Role.SCANNER)

    response = _client_for(buyer).put(
        _config_url(organization, on_sale_event),
        {"enabled": True, "admit_rate_per_minute": 30},
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_owner_can_enable_the_waiting_room(
    organization: Organization, on_sale_event: Event, owner: User
) -> None:
    response = _client_for(owner).put(
        _config_url(organization, on_sale_event),
        {"enabled": True, "admit_rate_per_minute": 30},
        format="json",
    )

    assert response.status_code == 200
    assert response.data == {"enabled": True, "admit_rate_per_minute": 30}


@pytest.mark.django_db
def test_joining_requires_authentication(on_sale_event: Event) -> None:
    response = APIClient().post(_queue_url(on_sale_event))

    assert response.status_code == 401


@pytest.mark.django_db
def test_joining_a_disabled_queue_says_not_required(
    on_sale_event: Event, buyer: User
) -> None:
    response = _client_for(buyer).post(_queue_url(on_sale_event))

    assert response.status_code == 200
    assert response.data["status"] == "not_required"


@pytest.mark.django_db
def test_joining_an_enabled_queue_returns_a_position(
    on_sale_event: Event, buyer: User
) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)

    response = _client_for(buyer).post(_queue_url(on_sale_event))

    assert response.status_code == 200
    assert response.data["status"] == "waiting"
    assert response.data["position"] == 1


@pytest.mark.django_db
def test_status_get_reflects_an_admitted_user(on_sale_event: Event, buyer: User) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    join_queue(event=on_sale_event, user=buyer)
    from apps.waitingroom.services import admit_next_batch

    admit_next_batch()

    response = _client_for(buyer).get(_queue_url(on_sale_event))

    assert response.status_code == 200
    assert response.data["status"] == "admitted"
    assert response.data["access_token"]


@pytest.mark.django_db
def test_seat_hold_without_a_token_is_refused_once_the_waiting_room_is_on(
    on_sale_event: Event, buyer: User
) -> None:
    from apps.venues.models import Seat

    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    seat = Seat.objects.get(event_seats__event=on_sale_event)

    response = _client_for(buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/",
        {"seat_ids": [str(seat.id)]},
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_seat_hold_succeeds_with_a_valid_token(on_sale_event: Event, buyer: User) -> None:
    from apps.venues.models import Seat
    from apps.waitingroom.services import admit_next_batch

    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    seat = Seat.objects.get(event_seats__event=on_sale_event)
    join_queue(event=on_sale_event, user=buyer)
    admit_next_batch()
    token = join_queue(event=on_sale_event, user=buyer).access_token

    response = _client_for(buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/",
        {"seat_ids": [str(seat.id)], "access_token": token},
        format="json",
    )

    assert response.status_code == 201
