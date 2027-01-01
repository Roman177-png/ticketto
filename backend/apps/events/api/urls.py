from django.urls import path

from apps.events.api.views import (
    EventDetailView,
    EventInventoryView,
    EventListCreateView,
    EventPriceAssignmentsView,
    EventTransitionView,
    TicketTypeListCreateView,
    TicketTypeSeatsView,
)

urlpatterns = [
    path("", EventListCreateView.as_view(), name="events-list-create"),
    path("<uuid:event_id>/", EventDetailView.as_view(), name="events-detail"),
    path("<uuid:event_id>/transition/", EventTransitionView.as_view(), name="events-transition"),
    path("<uuid:event_id>/inventory/", EventInventoryView.as_view(), name="events-inventory"),
    path(
        "<uuid:event_id>/price-assignments/",
        EventPriceAssignmentsView.as_view(),
        name="events-price-assignments",
    ),
    path(
        "<uuid:event_id>/ticket-types/",
        TicketTypeListCreateView.as_view(),
        name="ticket-types-list-create",
    ),
    path(
        "<uuid:event_id>/ticket-types/<uuid:ticket_type_id>/seats/",
        TicketTypeSeatsView.as_view(),
        name="ticket-types-seats",
    ),
]
