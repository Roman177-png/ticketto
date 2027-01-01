import uuid

from django.core.cache import cache
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.api.serializers import (
    PublicEventDetailSerializer,
    PublicEventFiltersSerializer,
    PublicEventListSerializer,
    PublicTicketTypeSerializer,
)
from apps.catalog.cache import CACHE_TTL, detail_cache_key, list_cache_key
from apps.common.api.pagination import paginated_response_serializer
from apps.common.exceptions import NotFoundError
from apps.common.pagination import DefaultTablePagination
from apps.events.selectors import (
    get_public_event,
    get_ticket_type_by_access_code,
    search_public_events,
)


class PublicEventListView(APIView):
    permission_classes = [permissions.AllowAny]
    pagination_class = DefaultTablePagination

    @extend_schema(
        operation_id="catalog_events_list",
        parameters=[
            OpenApiParameter("q", str, required=False),
            OpenApiParameter("city", str, required=False),
            OpenApiParameter("category", str, required=False),
            OpenApiParameter("date_from", str, required=False),
            OpenApiParameter("date_to", str, required=False),
            OpenApiParameter("min_price", str, required=False),
            OpenApiParameter("max_price", str, required=False),
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: paginated_response_serializer(PublicEventListSerializer)},
    )
    def get(self, request: Request) -> Response:
        filters_serializer = PublicEventFiltersSerializer(data=request.query_params)
        filters_serializer.is_valid(raise_exception=True)
        filters = filters_serializer.validated_data

        cache_key_params = "&".join(
            f"{key}={value}" for key, value in sorted(request.query_params.items())
        )
        cache_key = list_cache_key(cache_key_params)
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        events = search_public_events(
            query=filters.get("q"),
            city=filters.get("city"),
            category=filters.get("category"),
            date_from=filters.get("date_from"),
            date_to=filters.get("date_to"),
            min_price=filters.get("min_price"),
            max_price=filters.get("max_price"),
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(events, request, view=self)
        response = paginator.get_paginated_response(PublicEventListSerializer(page, many=True).data)
        cache.set(cache_key, response.data, timeout=CACHE_TTL)
        return response


class PublicEventDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="catalog_events_retrieve", responses={200: PublicEventDetailSerializer}
    )
    def get(self, request: Request, event_id: uuid.UUID) -> Response:
        cache_key = detail_cache_key(event_id)
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        event = get_public_event(event_id=event_id)
        data = PublicEventDetailSerializer(event).data
        cache.set(cache_key, data, timeout=CACHE_TTL)
        return Response(data)


class PublicTicketTypeAccessCodeView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="catalog_events_access_code_retrieve",
        parameters=[OpenApiParameter("code", str, required=True)],
        responses={200: PublicTicketTypeSerializer},
    )
    def get(self, request: Request, event_id: uuid.UUID) -> Response:
        event = get_public_event(event_id=event_id)
        ticket_type = get_ticket_type_by_access_code(
            event=event, code=request.query_params.get("code", "")
        )
        if ticket_type is None:
            raise NotFoundError("No hidden ticket type matches this access code.")
        return Response(PublicTicketTypeSerializer(ticket_type).data)
