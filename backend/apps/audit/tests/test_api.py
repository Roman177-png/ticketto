import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.audit.services import record_action
from apps.organizations.models import Organization


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_audit_log_requires_authentication(organization: Organization) -> None:
    response = APIClient().get(f"/api/organizations/{organization.id}/audit-log/")

    assert response.status_code == 401


@pytest.mark.django_db
def test_non_managing_member_cannot_see_the_audit_log(organization: Organization) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).get(f"/api/organizations/{organization.id}/audit-log/")

    assert response.status_code in (403, 404)


@pytest.mark.django_db
def test_owner_sees_entries_newest_first(organization: Organization, owner: User) -> None:
    record_action(organization=organization, actor=owner, action="member.invited")
    record_action(organization=organization, actor=owner, action="event.transitioned")

    response = _client_for(owner).get(f"/api/organizations/{organization.id}/audit-log/")

    assert response.status_code == 200
    actions = [entry["action"] for entry in response.data["results"]]
    assert actions == ["event.transitioned", "member.invited"]


@pytest.mark.django_db
def test_inviting_a_member_is_recorded_in_the_audit_log(
    organization: Organization, owner: User
) -> None:
    client = _client_for(owner)

    response = client.post(
        f"/api/organizations/{organization.id}/invitations/",
        {"email": "new-member@example.com", "role": "manager"},
        format="json",
    )
    assert response.status_code == 201

    log_response = client.get(f"/api/organizations/{organization.id}/audit-log/")
    actions = [entry["action"] for entry in log_response.data["results"]]
    assert "member.invited" in actions
