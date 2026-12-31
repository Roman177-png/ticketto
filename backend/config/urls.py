from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("", include("django_prometheus.urls")),
    path("admin/", admin.site.urls),
    path("api/", include("apps.common.api.urls")),
    path("api/auth/", include("apps.accounts.api.urls")),
    path("api/organizations/", include("apps.organizations.api.urls")),
    path("api/organizations/<uuid:organization_id>/venues/", include("apps.venues.api.urls")),
    path("api/organizations/<uuid:organization_id>/events/", include("apps.events.api.urls")),
    path(
        "api/organizations/<uuid:organization_id>/events/<uuid:event_id>/discount-codes/",
        include("apps.orders.api.organizer_urls"),
    ),
    path("api/catalog/events/", include("apps.catalog.api.urls")),
    path("api/events/", include("apps.inventory.api.urls")),
    path("api/events/", include("apps.waitingroom.api.urls")),
    path(
        "api/organizations/<uuid:organization_id>/events/<uuid:event_id>/waiting-room/",
        include("apps.waitingroom.api.organizer_urls"),
    ),
    path("api/orders/", include("apps.orders.api.urls")),
    path(
        "api/orders/<uuid:order_id>/payment-session/",
        include("apps.payments.api.order_urls"),
    ),
    path("api/payments/webhooks/", include("apps.payments.api.webhook_urls")),
    path("api/tickets/", include("apps.tickets.api.urls")),
    path(
        "api/organizations/<uuid:organization_id>/events/<uuid:event_id>/checkin/",
        include("apps.checkin.api.urls"),
    ),
    path(
        "api/organizations/<uuid:organization_id>/events/<uuid:event_id>/cancellation-report/",
        include("apps.orders.api.event_report_urls"),
    ),
    path("api/resale/listings/", include("apps.resale.api.urls")),
    path(
        "api/organizations/<uuid:organization_id>/events/<uuid:event_id>/analytics/",
        include("apps.analytics.api.urls"),
    ),
    path(
        "api/organizations/<uuid:organization_id>/audit-log/",
        include("apps.audit.api.urls"),
    ),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]
