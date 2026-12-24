from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User

Scope = dict[str, Any]
Receive = Callable[[], Awaitable[dict[str, Any]]]
Send = Callable[[dict[str, Any]], Awaitable[None]]


@database_sync_to_async
def _user_from_token(token: str) -> User | AnonymousUser:
    from django.conf import settings

    try:
        access_token = AccessToken(token)  # type: ignore[arg-type]
        claim = str(settings.SIMPLE_JWT["USER_ID_CLAIM"])
        user_id = str(access_token[claim])
        return User.objects.get(id=user_id)
    except (TokenError, User.DoesNotExist, KeyError):
        return AnonymousUser()


class JWTAuthMiddleware(BaseMiddleware):
    """Attaches the user for a valid `?token=` access token, anonymous otherwise.

    The seat map is public to view, so a missing or invalid token never rejects the
    connection — it just means the client is treated as anonymous.
    """

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> Any:
        query_string = scope.get("query_string", b"").decode()
        token = parse_qs(query_string).get("token", [None])[0]
        scope["user"] = await _user_from_token(token) if token else AnonymousUser()
        return await super().__call__(scope, receive, send)
