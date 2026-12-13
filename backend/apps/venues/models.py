from django.db import models

from apps.common.models import BaseModel
from apps.organizations.models import Organization


class Venue(BaseModel):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="venues")
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=120, blank=True)
    address = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return self.name


class Section(BaseModel):
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=120)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["venue", "name"], name="unique_section_name_per_venue"),
        ]

    def __str__(self) -> str:
        return f"{self.venue_id} / {self.name}"


class Row(BaseModel):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="rows")
    name = models.CharField(max_length=60)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["section", "name"], name="unique_row_name_per_section"),
        ]

    def __str__(self) -> str:
        return f"{self.section_id} / {self.name}"


class Seat(BaseModel):
    class SeatType(models.TextChoices):
        STANDARD = "standard", "Standard"
        ACCESSIBLE = "accessible", "Accessible"

    row = models.ForeignKey(Row, on_delete=models.CASCADE, related_name="seats")
    label = models.CharField(max_length=20)
    x = models.FloatField()
    y = models.FloatField()
    seat_type = models.CharField(max_length=20, choices=SeatType.choices, default=SeatType.STANDARD)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["row", "label"], name="unique_seat_label_per_row"),
        ]

    def __str__(self) -> str:
        return f"{self.row_id} / {self.label}"


class GeneralAdmissionZone(BaseModel):
    venue = models.ForeignKey(
        Venue, on_delete=models.CASCADE, related_name="general_admission_zones"
    )
    name = models.CharField(max_length=120)
    capacity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["venue", "name"], name="unique_ga_zone_name_per_venue"),
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0), name="ga_zone_capacity_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.venue_id} / {self.name}"
