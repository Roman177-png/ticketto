from django.urls import path

from apps.venues.api.views import (
    VenueDetailView,
    VenueLayoutView,
    VenueListCreateView,
    VenueSeatsView,
)

urlpatterns = [
    path("", VenueListCreateView.as_view(), name="venues-list-create"),
    path("<uuid:venue_id>/", VenueDetailView.as_view(), name="venues-detail"),
    path("<uuid:venue_id>/layout/", VenueLayoutView.as_view(), name="venues-layout"),
    path("<uuid:venue_id>/seats/", VenueSeatsView.as_view(), name="venues-seats"),
]
