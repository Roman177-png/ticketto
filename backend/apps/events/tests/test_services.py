from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import User
from apps.common.exceptions import ConflictError, ValidationError
from apps.common.money import Money
from apps.events.models import Event, PriceAssignment
from apps.events.services import (
    assign_seats_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.organizations.models import Organization
from apps.venues.models import Seat, Venue


@pytest.mark.django_db
def test_create_event_rejects_end_before_start(organization: Organization, venue: Venue) -> None:
    starts_at = datetime(2027, 1, 1, 20, 0, tzinfo=UTC)

    with pytest.raises(ValidationError):
        create_event(
            organization=organization,
            venue=venue,
            name="Bad Event",
            starts_at=starts_at,
            ends_at=starts_at - timedelta(hours=1),
        )


@pytest.mark.django_db
def test_create_event_rejects_venue_from_other_organization(owner: User, venue: Venue) -> None:
    from apps.organizations.services import create_organization

    other_org = create_organization(owner=owner, name="Other Org")
    starts_at = datetime(2027, 1, 1, 20, 0, tzinfo=UTC)

    with pytest.raises(ValidationError):
        create_event(
            organization=other_org,
            venue=venue,
            name="Cross Org Event",
            starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=1),
        )


@pytest.mark.django_db
def test_valid_transition_updates_status(event: Event) -> None:
    updated = transition_event(event=event, to_status=Event.Status.PUBLISHED)

    assert updated.status == Event.Status.PUBLISHED


@pytest.mark.django_db
def test_invalid_transition_raises_conflict(event: Event) -> None:
    with pytest.raises(ConflictError):
        transition_event(event=event, to_status=Event.Status.ON_SALE)


@pytest.mark.django_db
def test_cannot_transition_out_of_finished(event: Event) -> None:
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    transition_event(event=event, to_status=Event.Status.ON_SALE)
    transition_event(event=event, to_status=Event.Status.FINISHED)

    with pytest.raises(ConflictError):
        transition_event(event=event, to_status=Event.Status.ON_SALE)


@pytest.mark.django_db
def test_sold_out_can_go_back_on_sale(event: Event) -> None:
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    transition_event(event=event, to_status=Event.Status.ON_SALE)
    transition_event(event=event, to_status=Event.Status.SOLD_OUT)

    updated = transition_event(event=event, to_status=Event.Status.ON_SALE)

    assert updated.status == Event.Status.ON_SALE


@pytest.mark.django_db
def test_create_price_tier_stores_money_fields(event: Event) -> None:
    price_tier = create_price_tier(
        event=event, name="VIP", price=Money(Decimal("199.99"), "PLN"), color="#ff0000"
    )

    assert price_tier.price_amount == Decimal("199.99")
    assert price_tier.price_currency == "PLN"


@pytest.mark.django_db
def test_assign_seats_to_tier_rejects_seat_from_other_venue(
    event: Event, organization: Organization
) -> None:
    from apps.venues.services import create_venue, import_venue_layout

    price_tier = create_price_tier(
        event=event, name="Standard", price=Money(Decimal("50.00"), "PLN"), color="#00ff00"
    )
    other_venue = create_venue(organization=organization, name="Other Hall")
    import_venue_layout(
        venue=other_venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [{"label": "1", "x": 0, "y": 0, "seat_type": "standard"}],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )
    foreign_seat = Seat.objects.get(row__section__venue=other_venue)

    with pytest.raises(ValidationError):
        assign_seats_to_tier(price_tier=price_tier, seats=[foreign_seat])


@pytest.mark.django_db
def test_assign_seats_to_tier_replaces_previous_assignment(event: Event) -> None:
    tier_a = create_price_tier(
        event=event, name="A", price=Money(Decimal("10.00"), "PLN"), color="#111111"
    )
    tier_b = create_price_tier(
        event=event, name="B", price=Money(Decimal("20.00"), "PLN"), color="#222222"
    )
    seat = Seat.objects.filter(row__section__venue=event.venue).first()
    assert seat is not None

    assign_seats_to_tier(price_tier=tier_a, seats=[seat])
    assign_seats_to_tier(price_tier=tier_b, seats=[seat])

    assignment = PriceAssignment.objects.get(event=event, seat=seat)
    assert assignment.price_tier_id == tier_b.id
