from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.test import APIRequestFactory

from apps.common.api.exception_handlers import custom_exception_handler
from apps.common.exceptions import ConflictError


def _context(path: str = "/api/widgets/1/") -> dict:
    request = APIRequestFactory().get(path)
    return {"request": request, "view": None, "args": (), "kwargs": {}}


def test_domain_error_becomes_a_problem_response() -> None:
    context = _context()

    response = custom_exception_handler(ConflictError("already exists"), context)

    assert response is not None
    assert response.status_code == 409
    assert response.data["title"] == "Conflict"
    assert response.data["detail"] == "already exists"
    assert response.data["instance"] == "/api/widgets/1/"
    assert context["request"].accepted_media_type == "application/problem+json"


def test_drf_validation_error_includes_field_errors() -> None:
    context = _context()

    detail = {"email": ["This field is required."]}
    response = custom_exception_handler(ValidationError(detail), context)

    assert response is not None
    assert response.status_code == 400
    assert response.data["errors"] == {"email": ["This field is required."]}


def test_drf_not_found_gets_mapped_title() -> None:
    context = _context()

    response = custom_exception_handler(NotFound(), context)

    assert response is not None
    assert response.status_code == 404
    assert response.data["title"] == "Resource not found"
