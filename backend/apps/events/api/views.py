import uuid
from decimal import Decimal
from typing import cast

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.services import record_action
from apps.common.api.pagination import paginated_response_serializer
from apps.common.money import Money
from apps.common.ordering import resolve_ordering
from apps.common.pagination import DefaultTablePagination
from apps.events.api.serializers import (
    EventCreateSerializer,
    EventSerializer,
    EventTransitionSerializer,
    InventorySummarySerializer,
    PriceAssignmentSerializer,
    PriceTierCreateSerializer,
    PriceTierSerializer,
    SeatAssignmentSerializer,
    ZoneAssignmentSerializer,
)
from apps.events.selectors import (
    EVENT_ORDERING_FIELDS,
    get_event_for_organization,
    get_price_tier_for_event,
    list_events_for_organization,
    list_price_assignments_for_event,
    list_price_tiers_for_event,
)
from apps.events.services import (
    assign_seats_to_tier,
    assign_zones_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.inventory.selectors import get_inventory_summary
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role
from apps.venues.selectors import get_seats_by_ids, get_venue_for_organization, get_zones_by_ids


class EventListCreateView(APIView):
    pagination_class = DefaultTablePagination

    @extend_schema(
        operation_id="organizations_events_list",
        parameters=[
            OpenApiParameter("status", str, required=False),
            OpenApiParameter("search", str, required=False),
            OpenApiParameter("ordering", str, required=False),
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: paginated_response_serializer(EventSerializer)},
    )
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        ordering = resolve_ordering(
            value=request.query_params.get("ordering"),
            allowed=EVENT_ORDERING_FIELDS,
            default="starts_at",
        )
        events = list_events_for_organization(
            organization=organization,
            status=request.query_params.get("status"),
            search=request.query_params.get("search"),
            ordering=ordering,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(events, request, view=self)
        return paginator.get_paginated_response(EventSerializer(page, many=True).data)

    @extend_schema(request=EventCreateSerializer, responses={201: EventSerializer})
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)

        serializer = EventCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        venue = get_venue_for_organization(organization=organization, venue_id=data.pop("venue_id"))

        event = create_event(organization=organization, venue=venue, **data)
        return Response(EventSerializer(event).data, status=status.HTTP_201_CREATED)


class EventDetailView(APIView):
    @extend_schema(responses={200: EventSerializer})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        return Response(EventSerializer(event).data)


class EventTransitionView(APIView):
    @extend_schema(request=EventTransitionSerializer, responses={200: EventSerializer})
    def post(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        serializer = EventTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        to_status = serializer.validated_data["to_status"]
        event = transition_event(event=event, to_status=to_status)
        record_action(
            organization=organization,
            actor=user,
            action="event.transitioned",
            target_type="event",
            target_id=str(event.id),
            metadata={"to_status": to_status},
        )
        return Response(EventSerializer(event).data)


class PriceTierListCreateView(APIView):
    @extend_schema(responses={200: PriceTierSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        price_tiers = list_price_tiers_for_event(event=event)
        return Response(PriceTierSerializer(price_tiers, many=True).data)

    @extend_schema(request=PriceTierCreateSerializer, responses={201: PriceTierSerializer})
    def post(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        serializer = PriceTierCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        price = Money(cast(Decimal, data["price_amount"]), data["price_currency"])
        price_tier = create_price_tier(
            event=event, name=data["name"], price=price, color=data["color"]
        )
        return Response(PriceTierSerializer(price_tier).data, status=status.HTTP_201_CREATED)


class PriceTierSeatsView(APIView):
    @extend_schema(request=SeatAssignmentSerializer, responses={204: None})
    def post(
        self,
        request: Request,
        organization_id: uuid.UUID,
        event_id: uuid.UUID,
        price_tier_id: uuid.UUID,
    ) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        price_tier = get_price_tier_for_event(event=event, price_tier_id=price_tier_id)

        serializer = SeatAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        seats = get_seats_by_ids(venue=event.venue, seat_ids=serializer.validated_data["seat_ids"])

        assign_seats_to_tier(price_tier=price_tier, seats=seats)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PriceTierZonesView(APIView):
    @extend_schema(request=ZoneAssignmentSerializer, responses={204: None})
    def post(
        self,
        request: Request,
        organization_id: uuid.UUID,
        event_id: uuid.UUID,
        price_tier_id: uuid.UUID,
    ) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        price_tier = get_price_tier_for_event(event=event, price_tier_id=price_tier_id)

        serializer = ZoneAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        zones = get_zones_by_ids(venue=event.venue, zone_ids=serializer.validated_data["zone_ids"])

        assign_zones_to_tier(price_tier=price_tier, zones=zones)
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventInventoryView(APIView):
    @extend_schema(responses={200: InventorySummarySerializer})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        summary = get_inventory_summary(event=event)
        return Response(InventorySummarySerializer(summary).data)


class EventPriceAssignmentsView(APIView):
    @extend_schema(responses={200: PriceAssignmentSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        assignments = list_price_assignments_for_event(event=event)
        return Response(PriceAssignmentSerializer(assignments, many=True).data)
