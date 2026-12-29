from django.urls import path

from apps.waitingroom.api.views import WaitingRoomConfigView

urlpatterns = [
    path("", WaitingRoomConfigView.as_view(), name="waiting-room-config"),
]
