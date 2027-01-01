from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth.models import AnonymousUser

from apps.common.exceptions import NotFoundError
from apps.events.selectors import get_public_event
from apps.inventory.selectors import list_public_seat_map
from apps.realtime.groups import seat_map_group, waiting_room_group
from apps.waitingroom.services import QueueStatus, join_queue


class SeatMapConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        event_id = self.scope["url_route"]["kwargs"]["event_id"]

        try:
            seats = await database_sync_to_async(self._load_seat_map)(event_id)
        except NotFoundError:
            await self.close(code=4404)
            return

        self.group_name = seat_map_group(event_id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json({"type": "seat.snapshot", "seats": seats})

    async def disconnect(self, code: int) -> None:
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    @staticmethod
    def _load_seat_map(event_id: str) -> list[dict]:
        event = get_public_event(event_id=event_id)
        entries = list_public_seat_map(event=event)
        for entry in entries:
            entry["seat_id"] = str(entry["seat_id"])
            if entry["price_tier_id"] is not None:
                entry["price_tier_id"] = str(entry["price_tier_id"])
            if entry["price_amount"] is not None:
                entry["price_amount"] = str(entry["price_amount"])
            if entry["service_fee_amount"] is not None:
                entry["service_fee_amount"] = str(entry["service_fee_amount"])
            if entry["total_price_amount"] is not None:
                entry["total_price_amount"] = str(entry["total_price_amount"])
        return entries

    async def seat_update(self, event: dict) -> None:
        await self.send_json({"type": "seat.update", "seats": event["seats"]})


class WaitingRoomConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        if isinstance(self.scope["user"], AnonymousUser):
            await self.close(code=4401)
            return

        event_id = self.scope["url_route"]["kwargs"]["event_id"]
        try:
            result = await database_sync_to_async(self._join)(event_id)
        except NotFoundError:
            await self.close(code=4404)
            return

        self.event_id = event_id
        self.group_name = waiting_room_group(event_id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json(_status_payload(result))

    async def disconnect(self, code: int) -> None:
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    def _join(self, event_id: str) -> QueueStatus:
        event = get_public_event(event_id=event_id)
        return join_queue(event=event, user=self.scope["user"])

    async def waiting_room_advanced(self, event: dict) -> None:
        result = await database_sync_to_async(self._join)(self.event_id)
        await self.send_json(_status_payload(result))


def _status_payload(result: QueueStatus) -> dict:
    return {
        "type": "waitingroom.status",
        "status": result.status,
        "position": result.position,
        "eta_seconds": result.eta_seconds,
        "access_token": result.access_token,
    }
