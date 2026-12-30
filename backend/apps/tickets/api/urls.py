from django.urls import path

from apps.tickets.api.views import (
    TicketDetailView,
    TicketListView,
    TicketPdfDownloadView,
    TicketTransferView,
)

urlpatterns = [
    path("", TicketListView.as_view(), name="tickets-list"),
    path("<uuid:ticket_id>/", TicketDetailView.as_view(), name="tickets-detail"),
    path("<uuid:ticket_id>/pdf/", TicketPdfDownloadView.as_view(), name="tickets-pdf"),
    path("<uuid:ticket_id>/transfer/", TicketTransferView.as_view(), name="tickets-transfer"),
]
