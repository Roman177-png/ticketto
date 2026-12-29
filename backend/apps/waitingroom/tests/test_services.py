import pytest

from apps.accounts.models import User
from apps.common.exceptions import PermissionDeniedError
from apps.events.models import Event
from apps.waitingroom.services import (
    admit_next_batch,
    join_queue,
    require_access,
    set_waiting_room_config,
    verify_access_token,
)


@pytest.mark.django_db
def test_join_queue_is_not_required_when_no_config_exists(
    on_sale_event: Event, buyer: User
) -> None:
    result = join_queue(event=on_sale_event, user=buyer)

    assert result.status == "not_required"
    assert result.position is None


@pytest.mark.django_db
def test_join_queue_is_not_required_when_disabled(on_sale_event: Event, buyer: User) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=False, admit_rate_per_minute=60)

    result = join_queue(event=on_sale_event, user=buyer)

    assert result.status == "not_required"


@pytest.mark.django_db
def test_joining_an_enabled_queue_returns_a_position_and_eta(
    on_sale_event: Event, buyer: User
) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)

    result = join_queue(event=on_sale_event, user=buyer)

    assert result.status == "waiting"
    assert result.position == 1
    assert result.eta_seconds == 1


@pytest.mark.django_db
def test_joining_twice_keeps_the_same_position(
    on_sale_event: Event, buyer: User, other_buyer: User
) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)

    first = join_queue(event=on_sale_event, user=buyer)
    join_queue(event=on_sale_event, user=other_buyer)
    rejoined = join_queue(event=on_sale_event, user=buyer)

    assert first.position == rejoined.position == 1


@pytest.mark.django_db
def test_queue_order_is_first_come_first_served(
    on_sale_event: Event, buyer: User, other_buyer: User
) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=12)

    join_queue(event=on_sale_event, user=buyer)
    join_queue(event=on_sale_event, user=other_buyer)

    admitted = admit_next_batch()

    assert admitted == 1
    assert verify_access_token(event=on_sale_event, user=buyer, token="anything") is False
    buyer_token = join_queue(event=on_sale_event, user=buyer).access_token
    assert buyer_token is not None
    assert verify_access_token(event=on_sale_event, user=buyer, token=buyer_token) is True
    assert join_queue(event=on_sale_event, user=other_buyer).status == "waiting"


@pytest.mark.django_db
def test_admission_pace_is_limited_by_the_configured_rate(
    on_sale_event: Event, buyer: User, other_buyer: User
) -> None:
    # 12/minute means exactly 1 credit per 5s tick, so only one of the two
    # waiting users is admitted on a single tick.
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=12)
    join_queue(event=on_sale_event, user=buyer)
    join_queue(event=on_sale_event, user=other_buyer)

    assert admit_next_batch() == 1


@pytest.mark.django_db
def test_require_access_rejects_a_missing_or_wrong_token(
    on_sale_event: Event, buyer: User
) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    join_queue(event=on_sale_event, user=buyer)

    with pytest.raises(PermissionDeniedError):
        require_access(event=on_sale_event, user=buyer, token=None)
    with pytest.raises(PermissionDeniedError):
        require_access(event=on_sale_event, user=buyer, token="not-the-real-token")


@pytest.mark.django_db
def test_require_access_passes_once_admitted(on_sale_event: Event, buyer: User) -> None:
    set_waiting_room_config(event=on_sale_event, enabled=True, admit_rate_per_minute=60)
    join_queue(event=on_sale_event, user=buyer)
    admit_next_batch()
    token = join_queue(event=on_sale_event, user=buyer).access_token

    require_access(event=on_sale_event, user=buyer, token=token)


@pytest.mark.django_db
def test_require_access_is_a_no_op_when_the_waiting_room_is_off(
    on_sale_event: Event, buyer: User
) -> None:
    require_access(event=on_sale_event, user=buyer, token=None)
