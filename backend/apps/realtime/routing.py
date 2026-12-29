from django.urls import re_path

from apps.realtime.consumers import SeatMapConsumer, WaitingRoomConsumer

websocket_urlpatterns = [
    re_path(
        r"^ws/events/(?P<event_id>[0-9a-f-]{36})/seats/$",
        SeatMapConsumer.as_asgi(),
    ),
    re_path(
        r"^ws/events/(?P<event_id>[0-9a-f-]{36})/waiting-room/$",
        WaitingRoomConsumer.as_asgi(),
    ),
]
