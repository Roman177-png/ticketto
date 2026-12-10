import redis
from django.conf import settings
from django.db import connection


def database_is_up() -> bool:
    try:
        connection.ensure_connection()
    except Exception:
        return False
    return True


def redis_is_up() -> bool:
    try:
        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
        return bool(client.ping())
    except Exception:
        return False
