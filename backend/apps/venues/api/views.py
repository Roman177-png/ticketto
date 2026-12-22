import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role
from apps.venues.api.serializers import (
    GeneralAdmissionZoneSerializer,
    SeatSerializer,
    VenueCreateSerializer,
    VenueLayoutInputSerializer,
    VenueLayoutSummarySerializer,
    VenueSerializer,
)
from apps.venues.selectors import (
    get_venue_for_organization,
    get_venue_layout,
    list_general_admission_zones_for_venue,
    list_seats_for_venue,
    list_venues_for_organization,
)
from apps.venues.services import create_venue, import_venue_layout


class VenueListCreateView(APIView):
    @extend_schema(responses={200: VenueSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        venues = list_venues_for_organization(organization=organization)
        return Response(VenueSerializer(venues, many=True).data)

    @extend_schema(request=VenueCreateSerializer, responses={201: VenueSerializer})
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)

        serializer = VenueCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        venue = create_venue(organization=organization, **serializer.validated_data)
        return Response(VenueSerializer(venue).data, status=status.HTTP_201_CREATED)


class VenueDetailView(APIView):
    @extend_schema(responses={200: VenueSerializer})
    def get(self, request: Request, organization_id: uuid.UUID, venue_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        venue = get_venue_for_organization(organization=organization, venue_id=venue_id)
        return Response(VenueSerializer(venue).data)


class VenueLayoutView(APIView):
    @extend_schema(responses={200: VenueLayoutInputSerializer})
    def get(self, request: Request, organization_id: uuid.UUID, venue_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        venue = get_venue_for_organization(organization=organization, venue_id=venue_id)
        return Response(get_venue_layout(venue=venue))

    @extend_schema(
        request=VenueLayoutInputSerializer, responses={200: VenueLayoutSummarySerializer}
    )
    def post(self, request: Request, organization_id: uuid.UUID, venue_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        venue = get_venue_for_organization(organization=organization, venue_id=venue_id)

        serializer = VenueLayoutInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        summary = import_venue_layout(venue=venue, **serializer.validated_data)
        return Response(VenueLayoutSummarySerializer(summary).data)


class VenueSeatsView(APIView):
    @extend_schema(responses={200: SeatSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID, venue_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        venue = get_venue_for_organization(organization=organization, venue_id=venue_id)
        seats = list_seats_for_venue(venue=venue)
        return Response(SeatSerializer(seats, many=True).data)


class VenueZonesView(APIView):
    @extend_schema(responses={200: GeneralAdmissionZoneSerializer(many=True)})
    def get(self, request: Request, organization_id: uuid.UUID, venue_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        venue = get_venue_for_organization(organization=organization, venue_id=venue_id)
        zones = list_general_admission_zones_for_venue(venue=venue)
        return Response(GeneralAdmissionZoneSerializer(zones, many=True).data)
