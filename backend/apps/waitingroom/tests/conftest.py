from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.money import Money
from apps.events.models import Event, PriceTier
from apps.events.services import create_event, create_price_tier, transition_event
from apps.inventory.services import generate_event_inventory
from apps.organizations.models import Organization
from apps.organizations.services import create_organization
from apps.venues.models import Venue
from apps.venues.services import create_venue, import_venue_layout
from apps.waitingroom.redis import get_client


@pytest.fixture(autouse=True)
def _flush_waitingroom_redis() -> Generator[None]:
    get_client().flushdb()
    yield
    get_client().flushdb()


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.fixture
def buyer() -> User:
    return register_user(email="buyer@example.com", password="a-strong-password-1")


@pytest.fixture
def other_buyer() -> User:
    return register_user(email="other-buyer@example.com", password="a-strong-password-1")


@pytest.fixture
def organization(owner: User) -> Organization:
    return create_organization(owner=owner, name="Acme Events")


@pytest.fixture
def venue(organization: Organization) -> Venue:
    venue = create_venue(organization=organization, name="Main Hall", city="Warsaw")
    import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [{"label": "1", "x": 0.0, "y": 0.0, "seat_type": "standard"}],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )
    return venue


@pytest.fixture
def event(organization: Organization, venue: Venue) -> Event:
    starts_at = datetime(2027, 6, 1, 18, 0, tzinfo=UTC)
    return create_event(
        organization=organization,
        venue=venue,
        name="Summer Concert",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=3),
    )


@pytest.fixture
def price_tier(event: Event) -> PriceTier:
    return create_price_tier(
        event=event, name="General", price=Money(Decimal("50.00"), "USD"), color="#c2540f"
    )


@pytest.fixture
def on_sale_event(event: Event, price_tier: PriceTier) -> Event:
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    event = transition_event(event=event, to_status=Event.Status.ON_SALE)
    generate_event_inventory(event=event)
    return event
