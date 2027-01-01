from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models

from apps.common.models import BaseModel
from apps.organizations.models import Organization
from apps.venues.models import Seat, Venue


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


class TicketType(BaseModel):
    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public"
        HIDDEN = "hidden", "Hidden"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ticket_types")
    name = models.CharField(max_length=120)
    price_amount = models.DecimalField(max_digits=10, decimal_places=2)
    price_currency = models.CharField(max_length=3)
    color = models.CharField(max_length=7)
    # null means seated: capacity is bounded by how many seats get assigned to this
    # type, not by a pool counter. A non-null value makes it a general admission type.
    capacity = models.PositiveIntegerField(null=True, blank=True)
    held = models.PositiveIntegerField(default=0)
    sold = models.PositiveIntegerField(default=0)
    sales_start_at = models.DateTimeField(null=True, blank=True)
    sales_end_at = models.DateTimeField(null=True, blank=True)
    per_order_limit = models.PositiveIntegerField(null=True, blank=True)
    per_buyer_limit = models.PositiveIntegerField(null=True, blank=True)
    visibility = models.CharField(
        max_length=10, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    access_code = models.CharField(max_length=40, blank=True, default="")
    access_code_max_uses = models.PositiveIntegerField(null=True, blank=True)
    access_code_used_count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "name"], name="unique_ticket_type_name_per_event"
            ),
            models.UniqueConstraint(
                fields=["event", "access_code"],
                condition=~models.Q(access_code=""),
                name="unique_ticket_type_access_code_per_event",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(capacity__isnull=True)
                    | models.Q(capacity__gte=models.F("sold") + models.F("held"))
                ),
                name="ticket_type_pool_not_oversold",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(access_code_max_uses__isnull=True)
                    | models.Q(access_code_used_count__lte=models.F("access_code_max_uses"))
                ),
                name="ticket_type_access_code_uses_within_limit",
            ),
        ]

    @property
    def is_general_admission(self) -> bool:
        return self.capacity is not None

    def __str__(self) -> str:
        return f"{self.event_id} / {self.name}"


class PriceAssignment(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="price_assignments")
    ticket_type = models.ForeignKey(
        TicketType, on_delete=models.CASCADE, related_name="assignments"
    )
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "seat"], name="unique_seat_price_assignment_per_event"
            ),
        ]
