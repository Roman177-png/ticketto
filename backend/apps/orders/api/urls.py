from django.urls import path

from apps.orders.api.views import (
    OrderCancelView,
    OrderCheckoutView,
    OrderDetailView,
    OrderDiscountView,
    OrderListCreateView,
)

urlpatterns = [
    path("", OrderListCreateView.as_view(), name="orders-list-create"),
    path("<uuid:order_id>/", OrderDetailView.as_view(), name="orders-detail"),
    path("<uuid:order_id>/discount/", OrderDiscountView.as_view(), name="orders-discount"),
    path("<uuid:order_id>/checkout/", OrderCheckoutView.as_view(), name="orders-checkout"),
    path("<uuid:order_id>/cancel/", OrderCancelView.as_view(), name="orders-cancel"),
]
