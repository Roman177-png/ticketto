import csv
import uuid
from typing import Any, cast

from django.http import StreamingHttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.analytics.api.serializers import (
    EventAnalyticsOverviewSerializer,
    SeatOccupancyPointSerializer,
)
from apps.analytics.selectors import (
    get_checkin_rate,
    get_revenue_per_tier,
    get_sales_over_time,
    get_seat_occupancy,
    stream_orders_csv_rows,
)
from apps.events.selectors import get_event_for_organization
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role


class _Echo:
    def write(self, value: str) -> str:
        return value


class EventAnalyticsOverviewView(APIView):
    @extend_schema(responses={200: EventAnalyticsOverviewSerializer})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        data: dict[str, Any] = {
            "sales_over_time": get_sales_over_time(event=event),
            "revenue_per_tier": get_revenue_per_tier(event=event),
            "checkin_rate": get_checkin_rate(event=event),
        }
        return Response(EventAnalyticsOverviewSerializer(data).data)


class EventSeatOccupancyView(APIView):
    @extend_schema(responses={200: SeatOccupancyPointSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        occupancy = get_seat_occupancy(event=event)
        return Response(SeatOccupancyPointSerializer(occupancy, many=True).data)


class EventOrdersExportView(APIView):
    @extend_schema(responses={200: None})
    def get(
        self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID
    ) -> StreamingHttpResponse:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        writer = csv.writer(_Echo())
        rows = (writer.writerow(row) for row in stream_orders_csv_rows(event=event))
        response = StreamingHttpResponse(rows, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="orders-{event.id}.csv"'
        return response
