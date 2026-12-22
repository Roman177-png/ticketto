from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models

from apps.common.models import BaseModel
from apps.organizations.models import Organization
from apps.venues.models import GeneralAdmissionZone, Seat, Venue


class Event(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ON_SALE = "on_sale", "On sale"
        SOLD_OUT = "sold_out", "Sold out"
        FINISHED = "finished", "Finished"
        CANCELLED = "cancelled", "Cancelled"

    class Category(models.TextChoices):
        CONCERT = "concert", "Concert"
        THEATER = "theater", "Theater"
        SPORTS = "sports", "Sports"
        CONFERENCE = "conference", "Conference"
        FESTIVAL = "festival", "Festival"
        OTHER = "other", "Other"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="events")
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="events")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    max_tickets_per_person = models.PositiveIntegerField(null=True, blank=True)
    # Maintained by a DB trigger (see migration 0002), not by application code.
    search_vector = SearchVectorField(null=True, blank=True, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="event_ends_after_starts",
            ),
        ]
        indexes = [
            GinIndex(fields=["search_vector"], name="event_search_vector_gin"),
            GinIndex(fields=["name"], name="event_name_trgm_gin", opclasses=["gin_trgm_ops"]),
        ]

    def __str__(self) -> str:
        return self.name


class PriceTier(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="price_tiers")
    name = models.CharField(max_length=120)
    price_amount = models.DecimalField(max_digits=10, decimal_places=2)
    price_currency = models.CharField(max_length=3)
    color = models.CharField(max_length=7)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "name"], name="unique_price_tier_name_per_event"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.name}"


class PriceAssignment(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="price_assignments")
    price_tier = models.ForeignKey(PriceTier, on_delete=models.CASCADE, related_name="assignments")
    seat = models.ForeignKey(
        Seat, on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    zone = models.ForeignKey(
        GeneralAdmissionZone, on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "seat"],
                condition=models.Q(seat__isnull=False),
                name="unique_seat_price_assignment_per_event",
            ),
            models.UniqueConstraint(
                fields=["event", "zone"],
                condition=models.Q(zone__isnull=False),
                name="unique_zone_price_assignment_per_event",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(seat__isnull=False, zone__isnull=True)
                    | models.Q(seat__isnull=True, zone__isnull=False)
                ),
                name="price_assignment_exactly_one_target",
            ),
        ]
