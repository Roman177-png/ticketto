from django.urls import path

from apps.orders.api.views import EventCancellationReportView

urlpatterns = [
    path("", EventCancellationReportView.as_view(), name="events-cancellation-report"),
]
