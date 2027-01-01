from django.urls import path

from apps.inventory.api.views import (
    GeneralAdmissionHoldDetailView,
    GeneralAdmissionHoldListCreateView,
    SeatHoldDetailView,
    SeatHoldListCreateView,
)

urlpatterns = [
    path(
        "<uuid:event_id>/seat-holds/",
        SeatHoldListCreateView.as_view(),
        name="seat-holds-list-create",
    ),
    path(
        "<uuid:event_id>/seat-holds/<uuid:hold_id>/",
        SeatHoldDetailView.as_view(),
        name="seat-holds-detail",
    ),
    path(
        "<uuid:event_id>/ga-holds/",
        GeneralAdmissionHoldListCreateView.as_view(),
        name="ga-holds-list-create",
    ),
    path(
        "<uuid:event_id>/ga-holds/<uuid:hold_id>/",
        GeneralAdmissionHoldDetailView.as_view(),
        name="ga-holds-detail",
    ),
]
