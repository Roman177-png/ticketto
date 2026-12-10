from datetime import timedelta
from typing import Literal, cast

from django.conf import settings
from rest_framework.response import Response


def set_refresh_cookie(response: Response, refresh_token: str) -> None:
    lifetime = cast(timedelta, settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"])
    samesite = cast(Literal["Lax", "Strict", "None"], settings.AUTH_COOKIE_SAMESITE)
    response.set_cookie(
        settings.AUTH_COOKIE_NAME,
        refresh_token,
        max_age=int(lifetime.total_seconds()),
        path=settings.AUTH_COOKIE_PATH,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=samesite,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(settings.AUTH_COOKIE_NAME, path=settings.AUTH_COOKIE_PATH)
