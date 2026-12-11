import re
from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.auth.tokens import default_token_generator
from rest_framework.test import APIClient

from apps.accounts.selectors import get_user_by_email
from apps.accounts.tokens import encode_uid
from apps.common.email import fake_email_sender


def _extract_query_params(link: str) -> dict[str, str]:
    uid_match = re.search(r"uid=([^&\s]+)", link)
    token_match = re.search(r"token=([^&\s]+)", link)
    assert uid_match is not None
    assert token_match is not None
    return {"uid": uid_match.group(1), "token": token_match.group(1)}


@pytest.mark.django_db(transaction=True)
def test_password_reset_flow(django_capture_on_commit_callbacks: Callable[..., Any]) -> None:
    client = APIClient()
    client.post(
        "/api/auth/register/",
        {"email": "reset@example.com", "password": "original-password-1"},
    )
    fake_email_sender.clear()

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post("/api/auth/password-reset/", {"email": "reset@example.com"})
    assert response.status_code == 202

    [message] = fake_email_sender.sent_messages
    params = _extract_query_params(message["body"])

    confirm_response = client.post(
        "/api/auth/password-reset/confirm/",
        {**params, "new_password": "brand-new-password-2"},
    )
    assert confirm_response.status_code == 204

    old_login = client.post(
        "/api/auth/login/",
        {"email": "reset@example.com", "password": "original-password-1"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login/",
        {"email": "reset@example.com", "password": "brand-new-password-2"},
    )
    assert new_login.status_code == 200


@pytest.mark.django_db
def test_password_reset_request_does_not_leak_whether_email_exists() -> None:
    client = APIClient()

    response = client.post("/api/auth/password-reset/", {"email": "nobody@example.com"})

    assert response.status_code == 202
    assert fake_email_sender.sent_messages == []


@pytest.mark.django_db
def test_password_reset_confirm_rejects_reused_token() -> None:
    client = APIClient()
    client.post(
        "/api/auth/register/",
        {"email": "reuse@example.com", "password": "original-password-1"},
    )

    user = get_user_by_email(email="reuse@example.com")
    assert user is not None
    uid = encode_uid(user)
    token = default_token_generator.make_token(user)

    first = client.post(
        "/api/auth/password-reset/confirm/",
        {"uid": uid, "token": token, "new_password": "second-password-2"},
    )
    assert first.status_code == 204

    second = client.post(
        "/api/auth/password-reset/confirm/",
        {"uid": uid, "token": token, "new_password": "third-password-3"},
    )
    assert second.status_code == 400
