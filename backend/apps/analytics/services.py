from django.db import transaction
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate

from apps.analytics.models import DailySalesStat
from apps.events.models import Event
from apps.orders.models import Order, OrderItem


@transaction.atomic
def recompute_daily_sales_for_event(*, event: Event) -> int:
    # Primary sales only: a resale doesn't bring new revenue to the organizer,
    # it just moves an already-sold seat between buyers.
    rows = (
        OrderItem.objects.filter(
            order__event=event, order__status=Order.Status.PAID, order__kind=Order.Kind.PRIMARY
        )
        .annotate(date=TruncDate("order__created_at"))
        .values("date", "ticket_type_id", "unit_price_currency")
        .annotate(tickets_sold=Count("id"), revenue_amount=Sum("unit_price_amount"))
    )

    updated = 0
    for row in rows:
        DailySalesStat.objects.update_or_create(
            event=event,
            ticket_type_id=row["ticket_type_id"],
            date=row["date"],
            defaults={
                "tickets_sold": row["tickets_sold"],
                "revenue_amount": row["revenue_amount"],
                "revenue_currency": row["unit_price_currency"],
            },
        )
        updated += 1
    return updated
