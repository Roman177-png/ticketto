from unittest.mock import patch

import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_liveness_returns_ok() -> None:
    response = APIClient().get("/api/health/live/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_readiness_returns_ok_when_db_and_redis_are_reachable() -> None:
    response = APIClient().get("/api/health/ready/")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": True, "redis": True}


@pytest.mark.django_db
def test_readiness_returns_503_when_redis_is_unreachable() -> None:
    with patch("apps.common.api.views.redis_is_up", return_value=False):
        response = APIClient().get("/api/health/ready/")

    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"
