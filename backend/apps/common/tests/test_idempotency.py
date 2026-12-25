import uuid

import pytest
from django.core.cache import cache
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.idempotency import idempotent

_calls = {"count": 0}


class _CountingView(APIView):
    @idempotent
    def post(self, request: Request) -> Response:
        _calls["count"] += 1
        return Response({"calls": _calls["count"]}, status=status.HTTP_201_CREATED)


@pytest.fixture(autouse=True)
def _reset() -> None:
    cache.clear()
    _calls["count"] = 0


def _request(user: User, key: str | None) -> Request:
    factory = APIRequestFactory()
    extra = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
    django_request = factory.post("/x", {}, **extra)
    force_authenticate(django_request, user=user)
    return Request(django_request)


@pytest.mark.django_db
def test_replays_the_stored_response_for_a_repeated_key() -> None:
    user = User(id=uuid.uuid4(), email="buyer@example.com")
    view = _CountingView()

    first = view.post(_request(user, "abc"))
    second = view.post(_request(user, "abc"))

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.data == second.data
    assert _calls["count"] == 1


@pytest.mark.django_db
def test_runs_normally_without_a_key() -> None:
    user = User(id=uuid.uuid4(), email="buyer@example.com")
    view = _CountingView()

    view.post(_request(user, None))
    view.post(_request(user, None))

    assert _calls["count"] == 2
