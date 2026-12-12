import uuid
from typing import cast

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.exceptions import PermissionDeniedError
from apps.organizations.api.serializers import (
    InvitationAcceptSerializer,
    InvitationCreateSerializer,
    InvitationSerializer,
    MembershipSerializer,
    OrganizationCreateSerializer,
    OrganizationSerializer,
)
from apps.organizations.models import Membership
from apps.organizations.selectors import (
    get_membership_for_user,
    get_organization_for_user,
    list_members,
    list_organizations_for_user,
)
from apps.organizations.services import accept_invitation, create_organization, invite_member

_MANAGING_ROLES = (Membership.Role.OWNER, Membership.Role.MANAGER)


class OrganizationListCreateView(APIView):
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        organizations = list_organizations_for_user(user=user)
        return Response(OrganizationSerializer(organizations, many=True).data)

    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = OrganizationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        organization = create_organization(owner=user, **serializer.validated_data)
        return Response(OrganizationSerializer(organization).data, status=status.HTTP_201_CREATED)


class OrganizationDetailView(APIView):
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        return Response(OrganizationSerializer(organization).data)


class MembershipListView(APIView):
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        members = list_members(organization=organization)
        return Response(MembershipSerializer(members, many=True).data)


class InvitationCreateView(APIView):
    def post(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        membership = get_membership_for_user(organization=organization, user=user)
        if membership is None or membership.role not in _MANAGING_ROLES:
            raise PermissionDeniedError("Only owners and managers can invite members.")

        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invitation = invite_member(
            organization=organization, invited_by=user, **serializer.validated_data
        )
        return Response(InvitationSerializer(invitation).data, status=status.HTTP_201_CREATED)


class InvitationAcceptView(APIView):
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        membership = accept_invitation(user=user, **serializer.validated_data)
        return Response(MembershipSerializer(membership).data, status=status.HTTP_201_CREATED)
