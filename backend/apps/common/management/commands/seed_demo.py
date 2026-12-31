from datetime import UTC, datetime, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.accounts.selectors import get_user_by_email
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError
from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import (
    assign_seats_to_tier,
    assign_zones_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.inventory.services import generate_event_inventory
from apps.organizations.models import Membership, Organization
from apps.organizations.services import create_organization
from apps.venues.models import GeneralAdmissionZone, Seat, Venue
from apps.venues.services import create_venue, import_venue_layout

PASSWORD = "DemoPass123!"

DEMO_ACCOUNTS = {
    "demo-owner@example.com": "owner",
    "demo-manager@example.com": Membership.Role.MANAGER,
    "demo-scanner@example.com": Membership.Role.SCANNER,
    "demo-buyer@example.com": None,
}


class Command(BaseCommand):
    help = "Seeds a demo organization, one account per role, and two ready-to-buy events."

    def handle(self, *args: object, **options: object) -> None:
        users = {email: self._get_or_create_user(email) for email in DEMO_ACCOUNTS}
        owner = users["demo-owner@example.com"]

        organization = Organization.objects.filter(slug="demo").first()
        if organization is None:
            organization = create_organization(owner=owner, name="Demo Org")
            organization.slug = "demo"
            organization.save(update_fields=["slug"])

        for email, role in DEMO_ACCOUNTS.items():
            if role in (None, "owner"):
                continue
            Membership.objects.get_or_create(
                organization=organization, user=users[email], defaults={"role": role}
            )

        venue = self._seed_seated_venue(organization)
        self._seed_seated_event(organization, venue)

        ga_venue = self._seed_general_admission_venue(organization)
        self._seed_general_admission_event(organization, ga_venue)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"Password for every account below: {PASSWORD}")
        for email, role in DEMO_ACCOUNTS.items():
            self.stdout.write(f"  {email} ({role or 'buyer'})")

    def _seed_seated_venue(self, organization: Organization) -> Venue:
        venue = Venue.objects.filter(organization=organization, name="Demo Concert Hall").first()
        if venue is not None:
            return venue
        venue = create_venue(organization=organization, name="Demo Concert Hall", city="Warsaw")
        rows = [
            {
                "name": str(row_index),
                "seats": [
                    {
                        "label": str(seat_index),
                        "x": float(seat_index * 30),
                        "y": float(row_index * 30),
                        "seat_type": "standard",
                    }
                    for seat_index in range(1, 9)
                ],
            }
            for row_index in range(1, 6)
        ]
        import_venue_layout(
            venue=venue, sections=[{"name": "Main floor", "rows": rows}], general_admission_zones=[]
        )
        return venue

    def _seed_seated_event(self, organization: Organization, venue: Venue) -> Event:
        event = Event.objects.filter(organization=organization, name="Demo Night").first()
        if event is None:
            event = create_event(
                organization=organization,
                venue=venue,
                name="Demo Night",
                category=Event.Category.CONCERT,
                description="A sold-out-in-minutes kind of show, minus the sold out part.",
                starts_at=datetime.now(UTC) + timedelta(days=30),
                ends_at=datetime.now(UTC) + timedelta(days=30, hours=3),
            )

        if not event.price_tiers.exists():
            seats = list(Seat.objects.filter(row__section__venue=venue))
            front_rows = {"1", "2"}
            vip_seats = [seat for seat in seats if seat.row.name in front_rows]
            general_seats = [seat for seat in seats if seat.row.name not in front_rows]

            vip_tier = create_price_tier(
                event=event,
                name="VIP",
                price=Money(amount=Decimal(150), currency="USD"),
                color="#B8322D",
            )
            general_tier = create_price_tier(
                event=event,
                name="General",
                price=Money(amount=Decimal(60), currency="USD"),
                color="#1B1B1B",
            )
            assign_seats_to_tier(price_tier=vip_tier, seats=vip_seats)
            assign_seats_to_tier(price_tier=general_tier, seats=general_seats)

        self._publish_and_go_on_sale(event)
        return event

    def _seed_general_admission_venue(self, organization: Organization) -> Venue:
        venue = Venue.objects.filter(organization=organization, name="Demo Workshop Loft").first()
        if venue is not None:
            return venue
        venue = create_venue(organization=organization, name="Demo Workshop Loft", city="Warsaw")
        import_venue_layout(
            venue=venue,
            sections=[],
            general_admission_zones=[{"name": "Main floor", "capacity": 40}],
        )
        return venue

    def _seed_general_admission_event(self, organization: Organization, venue: Venue) -> Event:
        event = Event.objects.filter(organization=organization, name="Demo Workshop").first()
        if event is None:
            event = create_event(
                organization=organization,
                venue=venue,
                name="Demo Workshop",
                category=Event.Category.CONFERENCE,
                description="Hands-on, no assigned seats, come as you are.",
                starts_at=datetime.now(UTC) + timedelta(days=14),
                ends_at=datetime.now(UTC) + timedelta(days=14, hours=4),
            )

        if not event.price_tiers.exists():
            zone = GeneralAdmissionZone.objects.get(venue=venue, name="Main floor")
            tier = create_price_tier(
                event=event,
                name="Entry",
                price=Money(amount=Decimal(25), currency="USD"),
                color="#1B1B1B",
            )
            assign_zones_to_tier(price_tier=tier, zones=[zone])

        self._publish_and_go_on_sale(event)
        return event

    @staticmethod
    def _publish_and_go_on_sale(event: Event) -> None:
        if event.status == Event.Status.DRAFT:
            transition_event(event=event, to_status=Event.Status.PUBLISHED)
        event.refresh_from_db()
        if event.status == Event.Status.PUBLISHED:
            generate_event_inventory(event=event)
            transition_event(event=event, to_status=Event.Status.ON_SALE)

    @staticmethod
    def _get_or_create_user(email: str) -> User:
        existing = get_user_by_email(email=email)
        if existing is not None:
            return existing
        try:
            user = register_user(email=email, password=PASSWORD)
        except ConflictError:
            retried = get_user_by_email(email=email)
            assert retried is not None
            user = retried
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        return user
