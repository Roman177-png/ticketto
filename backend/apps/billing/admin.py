from django.contrib import admin
from django.http import HttpRequest

from apps.billing.models import PlatformFeeSettings


@admin.register(PlatformFeeSettings)
class PlatformFeeSettingsAdmin(admin.ModelAdmin):
    list_display = ("commission_per_ticket_amount", "payment_cost_markup_percent", "updated_at")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not PlatformFeeSettings.objects.exists()

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
