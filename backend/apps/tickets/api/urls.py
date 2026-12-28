from django.urls import path

from apps.tickets.api.views import TicketDetailView, TicketListView, TicketPdfDownloadView

urlpatterns = [
    path("", TicketListView.as_view(), name="tickets-list"),
    path("<uuid:ticket_id>/", TicketDetailView.as_view(), name="tickets-detail"),
    path("<uuid:ticket_id>/pdf/", TicketPdfDownloadView.as_view(), name="tickets-pdf"),
]
