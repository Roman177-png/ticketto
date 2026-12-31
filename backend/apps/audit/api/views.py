import uuid
from typing import cast

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.api.serializers import AuditLogEntrySerializer
from apps.audit.selectors import list_audit_log_for_organization
from apps.common.api.pagination import paginated_response_serializer
from apps.common.pagination import DefaultTablePagination
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role


class AuditLogListView(APIView):
    pagination_class = DefaultTablePagination

    @extend_schema(
        operation_id="organizations_audit_log_list",
        parameters=[
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: paginated_response_serializer(AuditLogEntrySerializer)},
    )
    def get(self, request: Request, organization_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)

        entries = list_audit_log_for_organization(organization=organization)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(entries, request, view=self)
        return paginator.get_paginated_response(AuditLogEntrySerializer(page, many=True).data)
