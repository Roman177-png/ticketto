import uuid

import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_response_always_has_a_request_id_header() -> None:
    response = APIClient().get("/api/health/live/")

    assert "X-Request-ID" in response.headers
    uuid.UUID(response.headers["X-Request-ID"])  # raises if not a valid UUID


@pytest.mark.django_db
def test_incoming_request_id_is_echoed_back() -> None:
    incoming_id = str(uuid.uuid4())

    response = APIClient().get("/api/health/live/", HTTP_X_REQUEST_ID=incoming_id)

    assert response.headers["X-Request-ID"] == incoming_id
