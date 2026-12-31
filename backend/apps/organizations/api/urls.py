from django.urls import path

from apps.organizations.api.views import (
    ConnectBalanceView,
    ConnectOnboardingView,
    ConnectSyncView,
    InvitationAcceptView,
    InvitationDetailView,
    InvitationListCreateView,
    MembershipDetailView,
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
        "<uuid:organization_id>/connect/onboarding/",
        ConnectOnboardingView.as_view(),
        name="organizations-connect-onboarding",
    ),
    path(
        "<uuid:organization_id>/connect/sync/",
        ConnectSyncView.as_view(),
        name="organizations-connect-sync",
    ),
    path(
        "<uuid:organization_id>/connect/balance/",
        ConnectBalanceView.as_view(),
        name="organizations-connect-balance",
    ),
    path(
        "<uuid:organization_id>/members/",
        MembershipListView.as_view(),
        name="organizations-members",
    ),
    path(
        "<uuid:organization_id>/members/<uuid:membership_id>/",
        MembershipDetailView.as_view(),
        name="organizations-member-detail",
    ),
    path(
        "<uuid:organization_id>/invitations/",
        InvitationListCreateView.as_view(),
        name="organizations-invitations",
    ),
    path(
        "<uuid:organization_id>/invitations/<uuid:invitation_id>/",
        InvitationDetailView.as_view(),
        name="organizations-invitation-detail",
    ),
]
