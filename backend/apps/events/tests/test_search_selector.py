from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from apps.common.money import Money
from apps.events.models import Event
from apps.events.selectors import search_public_events
from apps.events.services import create_event, create_ticket_type, transition_event
from apps.organizations.models import Organization
from apps.venues.models import Venue


def _on_sale_event(
    *,
    organization: Organization,
    venue: Venue,
    name: str,
    category: str = Event.Category.OTHER,
    starts_at: datetime | None = None,
) -> Event:
    starts_at = starts_at or datetime(2027, 8, 1, 20, 0, tzinfo=UTC)
    event = create_event(
        organization=organization,
        venue=venue,
        name=name,
        description=f"{name} description",
        category=category,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=2),
    )
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    return transition_event(event=event, to_status=Event.Status.ON_SALE)


@pytest.mark.django_db
def test_search_excludes_draft_events(organization: Organization, venue: Venue) -> None:
    create_event(
        organization=organization,
        venue=venue,
        name="Still Draft",
        starts_at=datetime(2027, 1, 1, 20, 0, tzinfo=UTC),
        ends_at=datetime(2027, 1, 1, 22, 0, tzinfo=UTC),
    )
    _on_sale_event(organization=organization, venue=venue, name="Visible Concert")

    results = list(search_public_events())

    assert [event.name for event in results] == ["Visible Concert"]


@pytest.mark.django_db
def test_search_filters_by_category_and_city(organization: Organization, venue: Venue) -> None:
    _on_sale_event(
        organization=organization, venue=venue, name="Jazz Night", category=Event.Category.CONCERT
    )
    _on_sale_event(
        organization=organization, venue=venue, name="Stand-up", category=Event.Category.THEATER
    )

    results = search_public_events(category=Event.Category.CONCERT)
    assert [event.name for event in results] == ["Jazz Night"]

    results = search_public_events(city="warsaw")
    assert {event.name for event in results} == {"Jazz Night", "Stand-up"}

    results = search_public_events(city="Krakow")
    assert list(results) == []


@pytest.mark.django_db
def test_search_filters_by_date_range(organization: Organization, venue: Venue) -> None:
    _on_sale_event(
        organization=organization,
        venue=venue,
        name="Early",
        starts_at=datetime(2027, 3, 1, 20, 0, tzinfo=UTC),
    )
    _on_sale_event(
        organization=organization,
        venue=venue,
        name="Late",
        starts_at=datetime(2027, 9, 1, 20, 0, tzinfo=UTC),
    )

    results = search_public_events(date_from=date(2027, 6, 1))
    assert [event.name for event in results] == ["Late"]

    results = search_public_events(date_to=date(2027, 6, 1))
    assert [event.name for event in results] == ["Early"]


@pytest.mark.django_db
def test_search_filters_by_price_range(organization: Organization, venue: Venue) -> None:
    cheap = _on_sale_event(organization=organization, venue=venue, name="Cheap Show")
    create_ticket_type(
        event=cheap, name="GA", price=Money(Decimal("20.00"), "USD"), color="#112233"
    )
    pricey = _on_sale_event(organization=organization, venue=venue, name="Pricey Show")
    create_ticket_type(
        event=pricey, name="VIP", price=Money(Decimal("200.00"), "USD"), color="#112233"
    )

    results = search_public_events(max_price=Decimal("50.00"))
    assert [event.name for event in results] == ["Cheap Show"]

    results = search_public_events(min_price=Decimal("100.00"))
    assert [event.name for event in results] == ["Pricey Show"]


@pytest.mark.django_db
def test_search_full_text_matches_name_and_description(
    organization: Organization, venue: Venue
) -> None:
    _on_sale_event(organization=organization, venue=venue, name="Rock Festival")
    _on_sale_event(organization=organization, venue=venue, name="Opera Gala")

    results = search_public_events(query="rock")
    assert [event.name for event in results] == ["Rock Festival"]


@pytest.mark.django_db
def test_search_trigram_fallback_tolerates_typos(organization: Organization, venue: Venue) -> None:
    _on_sale_event(organization=organization, venue=venue, name="Concert Night")

    results = search_public_events(query="consert")

    assert [event.name for event in results] == ["Concert Night"]
