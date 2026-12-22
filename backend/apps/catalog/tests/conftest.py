from datetime import UTC, datetime, timedelta

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.events.services import create_event, transition_event
from apps.organizations.models import Organization
from apps.organizations.services import create_organization
from apps.venues.models import Venue
from apps.venues.services import create_venue


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.fixture
def organization(owner: User) -> Organization:
    return create_organization(owner=owner, name="Acme Events")


@pytest.fixture
def venue(organization: Organization) -> Venue:
    return create_venue(organization=organization, name="Main Hall", city="Warsaw")


@pytest.fixture
def on_sale_event(organization: Organization, venue: Venue) -> Event:
    starts_at = datetime(2027, 8, 1, 20, 0, tzinfo=UTC)
    event = create_event(
        organization=organization,
        venue=venue,
        name="Summer Concert",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=3),
    )
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    return transition_event(event=event, to_status=Event.Status.ON_SALE)
