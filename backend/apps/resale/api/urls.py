from django.urls import path

from apps.resale.api.views import ListingDetailView, ListingListCreateView, ListingPurchaseView

urlpatterns = [
    path("", ListingListCreateView.as_view(), name="resale-listings-list-create"),
    path("<uuid:listing_id>/", ListingDetailView.as_view(), name="resale-listings-detail"),
    path(
        "<uuid:listing_id>/purchase/",
        ListingPurchaseView.as_view(),
        name="resale-listings-purchase",
    ),
]
