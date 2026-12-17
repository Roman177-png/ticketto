from rest_framework import serializers

from apps.venues.models import Seat


class VenueSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    city = serializers.CharField(read_only=True)
    address = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class SeatSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]
    x = serializers.FloatField(read_only=True)
    y = serializers.FloatField(read_only=True)
    seat_type = serializers.CharField(read_only=True)
    row_name = serializers.CharField(source="row.name", read_only=True)
    section_name = serializers.CharField(source="row.section.name", read_only=True)


class GeneralAdmissionZoneSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    capacity = serializers.IntegerField(read_only=True)


class VenueCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    city = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    address = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class SeatInputSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=20)  # type: ignore[assignment]
    x = serializers.FloatField()
    y = serializers.FloatField()
    seat_type = serializers.ChoiceField(
        choices=Seat.SeatType.choices, default=Seat.SeatType.STANDARD
    )


class RowInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    seats = SeatInputSerializer(many=True)

    def validate_seats(self, seats: list[dict]) -> list[dict]:
        if not seats:
            raise serializers.ValidationError("A row must have at least one seat.")
        labels = [seat["label"] for seat in seats]
        if len(labels) != len(set(labels)):
            raise serializers.ValidationError("Seat labels must be unique within a row.")
        return seats


class SectionInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    rows = RowInputSerializer(many=True)

    def validate_rows(self, rows: list[dict]) -> list[dict]:
        if not rows:
            raise serializers.ValidationError("A section must have at least one row.")
        names = [row["name"] for row in rows]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Row names must be unique within a section.")
        return rows


class GeneralAdmissionZoneInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    capacity = serializers.IntegerField(min_value=1)


class VenueLayoutInputSerializer(serializers.Serializer):
    sections = SectionInputSerializer(many=True, required=False, default=list)
    general_admission_zones = GeneralAdmissionZoneInputSerializer(
        many=True, required=False, default=list
    )

    def validate_sections(self, sections: list[dict]) -> list[dict]:
        names = [section["name"] for section in sections]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Section names must be unique within a venue.")
        return sections

    def validate_general_admission_zones(self, zones: list[dict]) -> list[dict]:
        names = [zone["name"] for zone in zones]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Zone names must be unique within a venue.")
        return zones


class VenueLayoutSummarySerializer(serializers.Serializer):
    sections = serializers.IntegerField(read_only=True)
    rows = serializers.IntegerField(read_only=True)
    seats = serializers.IntegerField(read_only=True)
    general_admission_zones = serializers.IntegerField(read_only=True)
