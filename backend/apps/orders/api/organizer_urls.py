from django.urls import path

from apps.orders.api.views import DiscountCodeListCreateView

urlpatterns = [
    path("", DiscountCodeListCreateView.as_view(), name="discount-codes-list-create"),
]
