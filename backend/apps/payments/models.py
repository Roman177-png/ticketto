from django.db import models

from apps.common.models import BaseModel
from apps.orders.models import Order


class Payment(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"
        DISPUTED = "disputed", "Disputed"

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="payment")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    provider = models.CharField(max_length=20, default="stripe")
    provider_session_id = models.CharField(max_length=200, unique=True)
    amount_total = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)
    # Filled in once the webhook confirms the charge: the processor's actual cut,
    # and what the platform kept after it (service fee minus that cut).
    processor_fee_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    margin_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.order_id} / {self.status}"


class ProcessedWebhookEvent(BaseModel):
    provider = models.CharField(max_length=20)
    provider_event_id = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_event_id"],
                name="unique_processed_webhook_event",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider} / {self.provider_event_id}"


class OutboxEvent(BaseModel):
    event_type = models.CharField(max_length=200)
    payload = models.JSONField()
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["processed_at", "created_at"], name="payments_outbox_pending_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} / {self.id}"
