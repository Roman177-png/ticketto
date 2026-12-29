from django.urls import path

from apps.waitingroom.api.views import WaitingRoomQueueView

urlpatterns = [
    path("<uuid:event_id>/waiting-room/", WaitingRoomQueueView.as_view(), name="waiting-room"),
]
