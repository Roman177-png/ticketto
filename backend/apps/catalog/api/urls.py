from django.urls import path

from apps.catalog.api.views import (
    PublicEventDetailView,
    PublicEventListView,
    PublicTicketTypeAccessCodeView,
)

urlpatterns = [
    path("", PublicEventListView.as_view(), name="catalog-events-list"),
    path("<uuid:event_id>/", PublicEventDetailView.as_view(), name="catalog-events-detail"),
    path(
        "<uuid:event_id>/access-code/",
        PublicTicketTypeAccessCodeView.as_view(),
        name="catalog-events-access-code",
    ),
]
