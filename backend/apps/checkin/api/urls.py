from django.urls import path

from apps.checkin.api.views import CheckInManifestView, CheckInSyncView

urlpatterns = [
    path("manifest/", CheckInManifestView.as_view(), name="checkin-manifest"),
    path("sync/", CheckInSyncView.as_view(), name="checkin-sync"),
]
