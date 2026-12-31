import secrets
import time
from dataclasses import dataclass
from typing import Literal, cast

from apps.accounts.models import User
from apps.common.events import dispatch
from apps.common.exceptions import PermissionDeniedError
from apps.common.metrics import WAITING_ROOM_QUEUE_LENGTH
from apps.events.models import Event
from apps.waitingroom.events import WaitingRoomAdvanced
from apps.waitingroom.models import WaitingRoomConfig
from apps.waitingroom.redis import get_client
from apps.waitingroom.selectors import get_config_for_event, list_enabled_configs

# Must match the "admit-from-waiting-rooms" entry in CELERY_BEAT_SCHEDULE: the
# admit rate is expressed per minute, this tick fraction is what actually gets
# credited to each event's bucket every time the task fires.
ADMIT_TICK_SECONDS = 5.0
ACCESS_TOKEN_TTL_SECONDS = 15 * 60

QueueStatusKind = Literal["not_required", "waiting", "admitted"]


@dataclass(frozen=True, slots=True)
class QueueStatus:
    status: QueueStatusKind
    position: int | None
    eta_seconds: int | None
    access_token: str | None


def _queue_key(event_id: object) -> str:
    return f"wr:{event_id}:queue"


def _admit_key(event_id: object, user_id: object) -> str:
    return f"wr:{event_id}:admit:{user_id}"


def _credit_key(event_id: object) -> str:
    return f"wr:{event_id}:credit"


def _waiting_status(*, event: Event, config: WaitingRoomConfig, user: User) -> QueueStatus:
    client = get_client()
    rank = cast("int | None", client.zrank(_queue_key(event.id), str(user.id)))
    position = (rank if rank is not None else 0) + 1
    rate = max(config.admit_rate_per_minute, 1)
    eta_seconds = int(position * 60 / rate)
    return QueueStatus(
        status="waiting", position=position, eta_seconds=eta_seconds, access_token=None
    )


def join_queue(*, event: Event, user: User) -> QueueStatus:
    config = get_config_for_event(event=event)
    if config is None or not config.enabled:
        return QueueStatus(
            status="not_required", position=None, eta_seconds=None, access_token=None
        )

    client = get_client()
    token = cast("str | None", client.get(_admit_key(event.id, user.id)))
    if token:
        return QueueStatus(status="admitted", position=None, eta_seconds=None, access_token=token)

    # NX: a user who already holds a spot (another tab, a reconnect) keeps their
    # original position instead of being pushed to the back of the queue.
    client.zadd(_queue_key(event.id), {str(user.id): time.time()}, nx=True)
    return _waiting_status(event=event, config=config, user=user)


def get_status(*, event: Event, user: User) -> QueueStatus:
    return join_queue(event=event, user=user)


def verify_access_token(*, event: Event, user: User, token: str | None) -> bool:
    config = get_config_for_event(event=event)
    if config is None or not config.enabled:
        return True
    if not token:
        return False
    stored = cast("str | None", get_client().get(_admit_key(event.id, user.id)))
    return stored is not None and secrets.compare_digest(stored, token)


def require_access(*, event: Event, user: User, token: str | None) -> None:
    if not verify_access_token(event=event, user=user, token=token):
        raise PermissionDeniedError("A waiting room access token is required for this event.")


def set_waiting_room_config(
    *, event: Event, enabled: bool, admit_rate_per_minute: int
) -> WaitingRoomConfig:
    config, _ = WaitingRoomConfig.objects.update_or_create(
        event=event,
        defaults={"enabled": enabled, "admit_rate_per_minute": admit_rate_per_minute},
    )
    return config


def admit_next_batch() -> int:
    client = get_client()
    total_admitted = 0

    for config in list_enabled_configs():
        event_id = config.event_id
        queue_key = _queue_key(event_id)
        credit_key = _credit_key(event_id)

        queue_length = client.zcard(queue_key)
        WAITING_ROOM_QUEUE_LENGTH.labels(event_id=str(event_id)).set(queue_length)
        if queue_length == 0:
            client.delete(credit_key)
            continue

        per_tick = config.admit_rate_per_minute * ADMIT_TICK_SECONDS / 60
        credit = float(client.incrbyfloat(credit_key, per_tick))
        admit_count = min(int(credit), queue_length)
        if admit_count <= 0:
            continue

        client.incrbyfloat(credit_key, -admit_count)
        admitted = cast("list[tuple[str, float]]", client.zpopmin(queue_key, admit_count))
        for user_id, _score in admitted:
            token = secrets.token_urlsafe(32)
            client.set(_admit_key(event_id, user_id), token, ex=ACCESS_TOKEN_TTL_SECONDS)

        if admitted:
            total_admitted += len(admitted)
            dispatch(WaitingRoomAdvanced(event_id=event_id))

    return total_admitted
