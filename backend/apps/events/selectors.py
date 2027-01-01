import uuid
from datetime import date
from decimal import Decimal
from typing import cast

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db import connection
from django.db.models import F, Max, Min, Q, QuerySet
from django.utils import timezone

from apps.common.exceptions import NotFoundError
from apps.events.models import Event, PriceAssignment, TicketType
from apps.organizations.models import Organization

EVENT_ORDERING_FIELDS = ("name", "starts_at", "status", "created_at")

PUBLIC_EVENT_STATUSES = (Event.Status.PUBLISHED, Event.Status.ON_SALE, Event.Status.SOLD_OUT)


def list_events_for_organization(
    *,
    organization: Organization,
    status: str | None = None,
    search: str | None = None,
    ordering: str = "starts_at",
) -> QuerySet[Event]:
    events = Event.objects.filter(organization=organization).select_related("venue")
    if status:
        events = events.filter(status=status)
    if search:
        events = events.filter(name__icontains=search)
    return events.order_by(ordering)


def get_event_for_organization(*, organization: Organization, event_id: uuid.UUID | str) -> Event:
    event = (
        Event.objects.filter(organization=organization, id=event_id).select_related("venue").first()
    )
    if event is None:
        raise NotFoundError("Event not found.")
    return event


def get_event_by_id(*, event_id: uuid.UUID | str) -> Event | None:
    return Event.objects.filter(id=event_id).select_related("venue").first()


def list_ticket_types_for_event(*, event: Event) -> QuerySet[TicketType]:
    return TicketType.objects.filter(event=event).order_by("name")


def get_ticket_type_for_event(*, event: Event, ticket_type_id: uuid.UUID | str) -> TicketType:
    ticket_type = TicketType.objects.filter(event=event, id=ticket_type_id).first()
    if ticket_type is None:
        raise NotFoundError("Ticket type not found.")
    return ticket_type


def get_ticket_type_by_access_code(*, event: Event, code: str) -> TicketType | None:
    if not code:
        return None
    return TicketType.objects.filter(
        event=event, visibility=TicketType.Visibility.HIDDEN, access_code__iexact=code
    ).first()


def list_price_assignments_for_event(*, event: Event) -> QuerySet[PriceAssignment]:
    return PriceAssignment.objects.filter(event=event).select_related("ticket_type")


def get_price_assignments_for_seats(
    *, event: Event, seat_ids: list[uuid.UUID]
) -> dict[uuid.UUID, PriceAssignment]:
    assignments = PriceAssignment.objects.filter(event=event, seat_id__in=seat_ids).select_related(
        "ticket_type"
    )
    return {cast(uuid.UUID, assignment.seat_id): assignment for assignment in assignments}


def search_public_events(
    *,
    query: str | None = None,
    city: str | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> QuerySet[Event]:
    events = (
        Event.objects.filter(status__in=PUBLIC_EVENT_STATUSES)
        .select_related("venue")
        .annotate(
            min_price=Min("ticket_types__price_amount"),
            max_price=Max("ticket_types__price_amount"),
        )
    )
    if city:
        events = events.filter(venue__city__iexact=city)
    if category:
        events = events.filter(category=category)
    if date_from:
        events = events.filter(starts_at__date__gte=date_from)
    if date_to:
        events = events.filter(starts_at__date__lte=date_to)
    if min_price is not None:
        events = events.filter(max_price__gte=min_price)
    if max_price is not None:
        events = events.filter(min_price__lte=max_price)

    if query:
        # pg_trgm's word-similarity default threshold (0.6) is too strict for the
        # single/double-letter typos this fallback exists to catch; 0.4 still rejects
        # unrelated words while matching e.g. "consert" against "Concert Night".
        with connection.cursor() as cursor:
            cursor.execute("SET pg_trgm.word_similarity_threshold = 0.4")

        search_query = SearchQuery(query, config="english", search_type="websearch")
        events = (
            events.filter(Q(search_vector=search_query) | Q(name__trigram_word_similar=query))
            .annotate(rank=SearchRank(F("search_vector"), search_query))
            .order_by("-rank", "starts_at")
        )
    else:
        events = events.order_by("starts_at")
    return events


def get_public_event(*, event_id: uuid.UUID | str) -> Event:
    event = (
        Event.objects.filter(id=event_id, status__in=PUBLIC_EVENT_STATUSES)
        .select_related("venue")
        .prefetch_related("ticket_types")
        .first()
    )
    if event is None:
        raise NotFoundError("Event not found.")
    return event


def list_public_ticket_types_for_event(*, event: Event) -> QuerySet[TicketType]:
    now = timezone.now()
    return (
        TicketType.objects.filter(event=event, visibility=TicketType.Visibility.PUBLIC)
        .filter(Q(sales_start_at__isnull=True) | Q(sales_start_at__lte=now))
        .filter(Q(sales_end_at__isnull=True) | Q(sales_end_at__gte=now))
        .order_by("name")
    )
