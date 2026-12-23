from django.urls import path

from apps.inventory.api.views import SeatHoldDetailView, SeatHoldListCreateView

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
]
