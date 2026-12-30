from django.urls import path

from apps.analytics.api.views import (
    EventAnalyticsOverviewView,
    EventOrdersExportView,
    EventSeatOccupancyView,
)

urlpatterns = [
    path("overview/", EventAnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("seat-occupancy/", EventSeatOccupancyView.as_view(), name="analytics-seat-occupancy"),
    path("orders-export/", EventOrdersExportView.as_view(), name="analytics-orders-export"),
]
