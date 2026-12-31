import uuid
from typing import cast

from django.conf import settings
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.services import record_action
from apps.common.api.pagination import paginated_response_serializer
from apps.common.ordering import resolve_ordering
from apps.common.pagination import DefaultTablePagination
from apps.organizations.api.serializers import (
    ConnectBalanceSerializer,
    ConnectOnboardingSerializer,
    InvitationAcceptSerializer,
    InvitationCreateSerializer,
    InvitationSerializer,
    MembershipRoleUpdateSerializer,
    MembershipSerializer,
    OrganizationCreateSerializer,
    OrganizationSerializer,
)
from apps.organizations.selectors import (
    MEMBER_ORDERING_FIELDS,
    get_organization_for_user,
    list_invitations_for_organization,
    list_members,
    list_organizations_for_user,
)
from apps.organizations.services import (
    accept_invitation,
    create_organization,
    get_connect_balance,
    invite_member,
    remove_member,
    require_managing_role,
    revoke_invitation,
    start_connect_onboarding,
    sync_connect_status,
    update_member_role,
)


class OrganizationListCreateView(APIView):
    @extend_schema(responses={200: OrganizationSerializer(many=True)})
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        organizations = list_organizations_for_user(user=user)
        return Response(OrganizationSerializer(organizations, many=True).data)

    @extend_schema(request=OrganizationCreateSerializer, responses={201: OrganizationSerializer})
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = OrganizationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        organization = create_organization(owner=user, **serializer.validated_data)
        return Response(OrganizationSerializer(organization).data, status=status.HTTP_201_CREATED)


class OrganizationDetailView(APIView):
    @extend_schema(responses={200: OrganizationSerializer})
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        return Response(OrganizationSerializer(organization).data)


class MembershipListView(APIView):
    pagination_class = DefaultTablePagination

    @extend_schema(
        operation_id="organizations_members_list",
        parameters=[
            OpenApiParameter("role", str, required=False),
            OpenApiParameter("ordering", str, required=False),
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: paginated_response_serializer(MembershipSerializer)},
    )
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        ordering = resolve_ordering(
            value=request.query_params.get("ordering"),
            allowed=MEMBER_ORDERING_FIELDS,
            default="role",
        )
        members = list_members(
            organization=organization,
            role=request.query_params.get("role"),
            ordering=ordering,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(members, request, view=self)
        return paginator.get_paginated_response(MembershipSerializer(page, many=True).data)


class MembershipDetailView(APIView):
    @extend_schema(request=MembershipRoleUpdateSerializer, responses={200: MembershipSerializer})
    def patch(
        self, request: Request, organization_id: uuid.UUID, membership_id: uuid.UUID
    ) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)

        serializer = MembershipRoleUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        membership = update_member_role(
            organization=organization,
            actor=user,
            membership_id=str(membership_id),
            role=serializer.validated_data["role"],
        )
        record_action(
            organization=organization,
            actor=user,
            action="member.role_changed",
            target_type="membership",
            target_id=str(membership.id),
            metadata={"role": membership.role},
        )
        return Response(MembershipSerializer(membership).data)

    @extend_schema(responses={204: None})
    def delete(
        self, request: Request, organization_id: uuid.UUID, membership_id: uuid.UUID
    ) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        remove_member(organization=organization, actor=user, membership_id=str(membership_id))
        record_action(
            organization=organization,
            actor=user,
            action="member.removed",
            target_type="membership",
            target_id=str(membership_id),
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class InvitationListCreateView(APIView):
    pagination_class = DefaultTablePagination

    @extend_schema(
        operation_id="organizations_invitations_list",
        parameters=[
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: paginated_response_serializer(InvitationSerializer)},
    )
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        invitations = list_invitations_for_organization(organization=organization)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(invitations, request, view=self)
        return paginator.get_paginated_response(InvitationSerializer(page, many=True).data)

    @extend_schema(request=InvitationCreateSerializer, responses={201: InvitationSerializer})
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)

        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invitation = invite_member(
            organization=organization, invited_by=user, **serializer.validated_data
        )
        record_action(
            organization=organization,
            actor=user,
            action="member.invited",
            target_type="invitation",
            target_id=str(invitation.id),
            metadata={"email": invitation.email, "role": invitation.role},
        )
        return Response(InvitationSerializer(invitation).data, status=status.HTTP_201_CREATED)


class InvitationDetailView(APIView):
    @extend_schema(responses={204: None})
    def delete(
        self, request: Request, organization_id: uuid.UUID, invitation_id: uuid.UUID
    ) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        revoke_invitation(organization=organization, actor=user, invitation_id=str(invitation_id))
        record_action(
            organization=organization,
            actor=user,
            action="invitation.revoked",
            target_type="invitation",
            target_id=str(invitation_id),
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class InvitationAcceptView(APIView):
    @extend_schema(request=InvitationAcceptSerializer, responses={201: MembershipSerializer})
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        membership = accept_invitation(user=user, **serializer.validated_data)
        return Response(MembershipSerializer(membership).data, status=status.HTTP_201_CREATED)


class ConnectOnboardingView(APIView):
    @extend_schema(request=None, responses={201: ConnectOnboardingSerializer})
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)

        return_url = f"{settings.FRONTEND_URL}/organizer/{organization.id}/settings?connected=1"
        refresh_url = f"{settings.FRONTEND_URL}/organizer/{organization.id}/settings"
        onboarding_url = start_connect_onboarding(
            organization=organization, user=user, return_url=return_url, refresh_url=refresh_url
        )
        return Response(
            ConnectOnboardingSerializer({"onboarding_url": onboarding_url}).data,
            status=status.HTTP_201_CREATED,
        )


class ConnectSyncView(APIView):
    @extend_schema(request=None, responses={200: OrganizationSerializer})
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)

        organization = sync_connect_status(organization=organization)
        return Response(OrganizationSerializer(organization).data)


class ConnectBalanceView(APIView):
    @extend_schema(responses={200: ConnectBalanceSerializer})
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)

        balance = get_connect_balance(organization=organization, user=user)
        return Response(
            ConnectBalanceSerializer(
                {
                    "available_amount": balance.available_amount,
                    "pending_amount": balance.pending_amount,
                    "currency": balance.currency,
                }
            ).data
        )
