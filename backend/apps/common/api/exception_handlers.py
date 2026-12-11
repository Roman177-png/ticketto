from typing import Any

from rest_framework import exceptions as drf_exceptions
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_exception_handler

from apps.common.exceptions import DomainError

_TITLES: dict[type[Exception], str] = {
    drf_exceptions.NotFound: "Resource not found",
    drf_exceptions.PermissionDenied: "Permission denied",
    drf_exceptions.NotAuthenticated: "Authentication required",
    drf_exceptions.AuthenticationFailed: "Authentication failed",
    drf_exceptions.Throttled: "Too many requests",
    drf_exceptions.MethodNotAllowed: "Method not allowed",
    drf_exceptions.ParseError: "Malformed request",
}


class ProblemJSONRenderer(JSONRenderer):
    media_type = "application/problem+json"


def _problem(
    request: Any, status_code: int, title: str, detail: str, code: str, errors: Any = None
) -> Response:
    body: dict[str, Any] = {
        "type": f"https://ticketo.dev/problems/{code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": request.path,
        "code": code,
    }
    if errors is not None:
        body["errors"] = errors

    response = Response(body, status=status_code)
    # DRF picks the renderer during content negotiation in `initial()`, long before this
    # handler runs, so mutating `request.accepted_renderer` is the only way to make
    # `finalize_response` serve `application/problem+json` instead of plain JSON.
    request.accepted_renderer = ProblemJSONRenderer()
    request.accepted_media_type = ProblemJSONRenderer.media_type
    return response


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    request = context["request"]

    if isinstance(exc, DomainError):
        return _problem(request, exc.status_code, exc.title, exc.detail, exc.code)

    if isinstance(exc, drf_exceptions.ValidationError):
        return _problem(
            request,
            status_code=400,
            title="Validation failed",
            detail="One or more fields failed validation.",
            code="validation_error",
            errors=exc.detail,
        )

    response = drf_default_exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data.get("detail") if isinstance(response.data, dict) else str(exc)
    title = _TITLES.get(type(exc), "Error")
    code = getattr(exc, "default_code", "error")
    return _problem(request, response.status_code, title, str(detail), str(code))
