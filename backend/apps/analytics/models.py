from django.db import models

from apps.common.models import BaseModel
from apps.events.models import Event, TicketType


class DailySalesStat(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="daily_sales_stats")
    ticket_type = models.ForeignKey(
        TicketType, on_delete=models.CASCADE, related_name="daily_sales_stats"
    )
    date = models.DateField()
    tickets_sold = models.PositiveIntegerField(default=0)
    revenue_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    revenue_currency = models.CharField(max_length=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "ticket_type", "date"], name="unique_daily_sales_stat"
            ),
        ]
        indexes = [
            models.Index(fields=["event", "date"], name="daily_sales_event_date_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.ticket_type_id} / {self.date}"
