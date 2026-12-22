from django.urls import path

from apps.events.api.views import (
    EventDetailView,
    EventInventoryView,
    EventListCreateView,
    EventPriceAssignmentsView,
    EventTransitionView,
    PriceTierListCreateView,
    PriceTierSeatsView,
    PriceTierZonesView,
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
        "<uuid:event_id>/price-tiers/",
        PriceTierListCreateView.as_view(),
        name="price-tiers-list-create",
    ),
    path(
        "<uuid:event_id>/price-tiers/<uuid:price_tier_id>/seats/",
        PriceTierSeatsView.as_view(),
        name="price-tiers-seats",
    ),
    path(
        "<uuid:event_id>/price-tiers/<uuid:price_tier_id>/zones/",
        PriceTierZonesView.as_view(),
        name="price-tiers-zones",
    ),
]
