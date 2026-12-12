from django.urls import path

from apps.organizations.api.views import (
    InvitationAcceptView,
    InvitationCreateView,
    MembershipListView,
    OrganizationDetailView,
    OrganizationListCreateView,
)

urlpatterns = [
    path("", OrganizationListCreateView.as_view(), name="organizations-list-create"),
    path(
        "invitations/accept/",
        InvitationAcceptView.as_view(),
        name="organizations-invitations-accept",
    ),
    path("<uuid:organization_id>/", OrganizationDetailView.as_view(), name="organizations-detail"),
    path(
        "<uuid:organization_id>/members/",
        MembershipListView.as_view(),
        name="organizations-members",
    ),
    path(
        "<uuid:organization_id>/invitations/",
        InvitationCreateView.as_view(),
        name="organizations-invitations",
    ),
]
