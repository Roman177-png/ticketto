import uuid

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.common.exceptions import NotFoundError
from apps.tickets.models import Ticket


def list_tickets_for_owner(*, owner: User) -> QuerySet[Ticket]:
    return (
        Ticket.objects.filter(owner=owner)
        .select_related("event", "event__venue", "seat", "order_item__ticket_type")
        .order_by("-created_at")
    )


def get_ticket_for_owner(*, ticket_id: uuid.UUID | str, owner: User) -> Ticket:
    ticket = (
        Ticket.objects.filter(id=ticket_id, owner=owner)
        .select_related("event", "event__venue", "seat", "order_item__ticket_type")
        .first()
    )
    if ticket is None:
        raise NotFoundError("Ticket not found.")
    return ticket


def get_ticket_by_id(*, ticket_id: uuid.UUID | str) -> Ticket | None:
    return Ticket.objects.filter(id=ticket_id).select_related("event").first()


def list_tickets_for_order(*, order_id: uuid.UUID | str) -> QuerySet[Ticket]:
    return Ticket.objects.filter(order_id=order_id)
