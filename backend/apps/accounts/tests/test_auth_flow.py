import re
from collections.abc import Callable
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.accounts.selectors import get_user_by_email
from apps.common.email import fake_email_sender


def _extract_query_params(link: str) -> dict[str, str]:
    uid_match = re.search(r"uid=([^&\s]+)", link)
    token_match = re.search(r"token=([^&\s]+)", link)
    assert uid_match is not None
    assert token_match is not None
    return {"uid": uid_match.group(1), "token": token_match.group(1)}


@pytest.mark.django_db(transaction=True)
def test_full_registration_login_refresh_logout_flow(
    django_capture_on_commit_callbacks: Callable[..., Any],
) -> None:
    client = APIClient()

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            "/api/auth/register/",
            {"email": "new@example.com", "password": "a-strong-password-1"},
        )
    assert response.status_code == 201

    user = get_user_by_email(email="new@example.com")
    assert user is not None
    assert user.is_email_verified is False

    [message] = fake_email_sender.sent_messages
    assert message["to"] == "new@example.com"
    params = _extract_query_params(message["body"])

    response = client.post("/api/auth/verify-email/", params)
    assert response.status_code == 200
    assert response.data["is_email_verified"] is True

    response = client.post(
        "/api/auth/login/",
        {"email": "new@example.com", "password": "a-strong-password-1"},
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" not in response.data
    first_refresh_cookie = response.cookies["refresh_token"].value
    assert first_refresh_cookie
    assert response.cookies["refresh_token"]["httponly"] is True

    access_token = response.data["access"]
    me_response = client.get(
        "/api/auth/me/",
        HTTP_AUTHORIZATION=f"Bearer {access_token}",
    )
    assert me_response.status_code == 200
    assert me_response.data["email"] == "new@example.com"

    client.cookies["refresh_token"] = first_refresh_cookie
    refresh_response = client.post("/api/auth/refresh/")
    assert refresh_response.status_code == 200
    assert "access" in refresh_response.data
    rotated_refresh_cookie = refresh_response.cookies["refresh_token"].value
    assert rotated_refresh_cookie != first_refresh_cookie

    client.cookies["refresh_token"] = first_refresh_cookie
    reuse_response = client.post("/api/auth/refresh/")
    assert reuse_response.status_code == 401

    client.cookies["refresh_token"] = rotated_refresh_cookie
    logout_response = client.post("/api/auth/logout/")
    assert logout_response.status_code == 205
    assert logout_response.cookies["refresh_token"].value == ""

    client.cookies["refresh_token"] = rotated_refresh_cookie
    post_logout_refresh = client.post("/api/auth/refresh/")
    assert post_logout_refresh.status_code == 401


@pytest.mark.django_db
def test_verify_email_rejects_invalid_token() -> None:
    client = APIClient()
    client.post(
        "/api/auth/register/",
        {"email": "someone@example.com", "password": "a-strong-password-1"},
    )

    response = client.post("/api/auth/verify-email/", {"uid": "invalid", "token": "invalid"})

    assert response.status_code == 400


@pytest.mark.django_db
def test_login_rejects_wrong_password() -> None:
    client = APIClient()
    client.post(
        "/api/auth/register/",
        {"email": "wrongpass@example.com", "password": "a-strong-password-1"},
    )

    response = client.post(
        "/api/auth/login/",
        {"email": "wrongpass@example.com", "password": "nope"},
    )

    assert response.status_code == 401
