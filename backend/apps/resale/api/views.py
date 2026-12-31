import uuid
from typing import cast

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.exceptions import ValidationError
from apps.orders.api.serializers import OrderSerializer
from apps.resale.api.serializers import ListingCreateSerializer, ListingSerializer
from apps.resale.selectors import get_listing_by_id, list_active_listings_for_event
from apps.resale.services import cancel_listing, create_listing, purchase_listing
from apps.tickets.selectors import get_ticket_for_owner


class ListingListCreateView(APIView):
    @extend_schema(
        operation_id="resale_listings_list",
        parameters=[OpenApiParameter("event_id", str, required=True)],
        responses={200: ListingSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        event_id = request.query_params.get("event_id")
        if not event_id:
            raise ValidationError("event_id is required.")
        listings = list_active_listings_for_event(event_id=event_id)
        return Response(ListingSerializer(listings, many=True).data)

    @extend_schema(
        operation_id="resale_listings_create",
        request=ListingCreateSerializer,
        responses={201: ListingSerializer},
    )
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = ListingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ticket = get_ticket_for_owner(
            ticket_id=serializer.validated_data["ticket_id"], owner=user
        )
        listing = create_listing(
            ticket=ticket, seller=user, price_amount=serializer.validated_data["price_amount"]
        )
        return Response(ListingSerializer(listing).data, status=status.HTTP_201_CREATED)


class ListingDetailView(APIView):
    @extend_schema(
        operation_id="resale_listings_cancel", request=None, responses={200: ListingSerializer}
    )
    def delete(self, request: Request, listing_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        listing = get_listing_by_id(listing_id=listing_id)
        listing = cancel_listing(listing=listing, seller=user)
        return Response(ListingSerializer(listing).data)


class ListingPurchaseView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "resale-purchase"

    @extend_schema(
        operation_id="resale_listings_purchase", request=None, responses={201: OrderSerializer}
    )
    def post(self, request: Request, listing_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        listing = get_listing_by_id(listing_id=listing_id)
        order = purchase_listing(listing=listing, buyer=user)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
