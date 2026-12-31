import json
from argparse import ArgumentParser
from datetime import UTC, datetime
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.accounts.selectors import get_user_by_email
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError
from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import (
    assign_seats_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.inventory.models import EventSeat, SeatHold
from apps.inventory.services import generate_event_inventory
from apps.orders.models import Order
from apps.organizations.models import Organization
from apps.organizations.services import create_organization
from apps.venues.models import Seat, Venue
from apps.venues.services import create_venue, import_venue_layout

BUYER_COUNT = 500
PASSWORD = "a-strong-password-1"


class Command(BaseCommand):
    help = "Seeds an event with 100 seats and 500 buyer accounts for the Locust load test."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Release all holds/orders from a previous run so every seat is available again.",
        )

    def handle(self, *args: object, **options: object) -> None:
        owner = self._get_or_create_user("loadtest-owner@example.com")

        organization = Organization.objects.filter(slug="load-test").first()
        if organization is None:
            organization = create_organization(owner=owner, name="Load Test Org")
            organization.slug = "load-test"
            organization.save(update_fields=["slug"])

        venue = Venue.objects.filter(organization=organization, name="Load Test Hall").first()
        if venue is None:
            venue = create_venue(organization=organization, name="Load Test Hall", city="Warsaw")
            rows = [
                {
                    "name": str(row_index),
                    "seats": [
                        {
                            "label": str(seat_index),
                            "x": float(seat_index),
                            "y": float(row_index),
                            "seat_type": "standard",
                        }
                        for seat_index in range(1, 11)
                    ],
                }
                for row_index in range(1, 11)
            ]
            import_venue_layout(
                venue=venue, sections=[{"name": "A", "rows": rows}], general_admission_zones=[]
            )

        event = Event.objects.filter(organization=organization, name="Load Test Night").first()
        if event is None:
            event = create_event(
                organization=organization,
                venue=venue,
                name="Load Test Night",
                starts_at=datetime(2030, 1, 1, tzinfo=UTC),
                ends_at=datetime(2030, 1, 1, 23, tzinfo=UTC),
            )

        if not event.price_tiers.exists():
            price_tier = create_price_tier(
                event=event,
                name="General",
                price=Money(amount=Decimal(50), currency="USD"),
                color="#000000",
            )
            seats = list(Seat.objects.filter(row__section__venue=venue))
            assign_seats_to_tier(price_tier=price_tier, seats=seats)

        # re-run safe regardless of which status a previous, possibly interrupted,
        # run left the event in
        if event.status == Event.Status.DRAFT:
            event = transition_event(event=event, to_status=Event.Status.PUBLISHED)
        if event.status == Event.Status.PUBLISHED:
            generate_event_inventory(event=event)
            event = transition_event(event=event, to_status=Event.Status.ON_SALE)

        if options["reset"]:
            Order.objects.filter(event=event).delete()
            SeatHold.objects.filter(event=event).delete()
            EventSeat.objects.filter(event=event).update(
                status=EventSeat.Status.AVAILABLE, hold=None
            )

        seat_ids = list(
            Seat.objects.filter(row__section__venue=venue).values_list("id", flat=True)
        )

        buyer_emails = [f"loadtest-buyer-{i:04d}@example.com" for i in range(BUYER_COUNT)]
        existing_emails = set(
            User.objects.filter(email__in=buyer_emails).values_list("email", flat=True)
        )
        missing_emails = [email for email in buyer_emails if email not in existing_emails]
        if missing_emails:
            # bypasses register_user: hashing the (identical) password once and
            # skipping Django's password-strength validator per user turns 500
            # individual PBKDF2 hashes into one, which is the only reason a fixture
            # this size finishes in seconds instead of minutes.
            hashed_password = make_password(PASSWORD)
            User.objects.bulk_create(
                User(email=email, password=hashed_password, is_active=True)
                for email in missing_emails
            )

        buyers = list(User.objects.filter(email__in=buyer_emails))
        # Locust mints its own load, authenticated as these buyers — minting tokens
        # here instead of hitting /api/auth/login/ keeps the test about seat
        # contention, not about the (separately real and desired) per-IP login
        # throttle, which would otherwise cap the whole run at a few logins a minute.
        tokens = {user.email: str(AccessToken.for_user(user)) for user in buyers}

        seed = {
            "event_id": str(event.id),
            "seat_ids": [str(seat_id) for seat_id in seat_ids],
            "buyer_emails": buyer_emails,
            "tokens": tokens,
        }
        self.stdout.write(json.dumps(seed))

    @staticmethod
    def _get_or_create_user(email: str) -> User:
        existing = get_user_by_email(email=email)
        if existing is not None:
            return existing
        try:
            return register_user(email=email, password=PASSWORD)
        except ConflictError:
            user = get_user_by_email(email=email)
            assert user is not None
            return user
