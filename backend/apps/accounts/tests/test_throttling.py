import pytest
from django.conf import settings
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_login_is_throttled_after_limit() -> None:
    cache.clear()
    rate: str = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth-login"]  # type: ignore[index]
    limit = int(rate.split("/")[0])

    client = APIClient()
    client.post(
        "/api/auth/register/",
        {"email": "throttle@example.com", "password": "a-strong-password-1"},
    )
    credentials = {"email": "throttle@example.com", "password": "wrong-password"}

    for _ in range(limit):
        response = client.post("/api/auth/login/", credentials)
        assert response.status_code == 401

    throttled = client.post("/api/auth/login/", credentials)

    assert throttled.status_code == 429
    assert throttled.data["code"] == "throttled"
