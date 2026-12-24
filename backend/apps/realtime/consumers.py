from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.common.exceptions import NotFoundError
from apps.events.selectors import get_public_event
from apps.inventory.selectors import list_public_seat_map
from apps.realtime.groups import seat_map_group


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
        return entries

    async def seat_update(self, event: dict) -> None:
        await self.send_json({"type": "seat.update", "seats": event["seats"]})
