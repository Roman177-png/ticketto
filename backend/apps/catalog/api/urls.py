from django.urls import path

from apps.catalog.api.views import PublicEventDetailView, PublicEventListView

urlpatterns = [
    path("", PublicEventListView.as_view(), name="catalog-events-list"),
    path("<uuid:event_id>/", PublicEventDetailView.as_view(), name="catalog-events-detail"),
]
