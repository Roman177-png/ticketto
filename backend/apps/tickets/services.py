from django.db import transaction
from django.utils import timezone

from apps.common.exceptions import NotFoundError, ValidationError
from apps.orders.models import Order
from apps.tickets.models import Ticket
from apps.tickets.selectors import get_ticket_by_id
from apps.tickets.signing import build_qr_payload, decode_and_verify_qr_payload


class StaleTicketVersionError(ValidationError):
    title = "Ticket has been superseded"
    code = "stale_ticket_version"


@transaction.atomic
def issue_tickets_for_order(*, order: Order) -> list[Ticket]:
    if order.status != Order.Status.PAID:
        raise ValidationError("Tickets can only be issued for a paid order.")

    existing = list(Ticket.objects.filter(order=order))
    if existing:
        # OrderPaid could in principle be dispatched more than once (e.g. a retried
        # outbox drain); issuing is a side effect with real consequences (an emailed
        # PDF), so this has to be idempotent on its own, not just rely on the outbox's.
        return existing

    return list(
        Ticket.objects.bulk_create(
            Ticket(
                order=order,
                order_item=item,
                event=order.event,
                seat_id=item.seat_id,
                owner=order.buyer,
            )
            for item in order.items.all()
        )
    )


def qr_payload_for(*, ticket: Ticket) -> str:
    return build_qr_payload(ticket_id=ticket.id, event_id=ticket.event_id, version=ticket.version)


def verify_ticket_qr(*, payload: str) -> Ticket:
    claims = decode_and_verify_qr_payload(payload)

    ticket = get_ticket_by_id(ticket_id=claims.ticket_id)
    if ticket is None or ticket.event_id != claims.event_id:
        raise NotFoundError("Ticket not found.")
    if ticket.version != claims.version:
        raise StaleTicketVersionError(
            "This ticket has been reissued; the old QR code is no longer valid."
        )
    return ticket


def mark_pdf_generated(*, ticket: Ticket, pdf_path: str) -> Ticket:
    ticket.pdf_path = pdf_path
    ticket.pdf_generated_at = timezone.now()
    ticket.save(update_fields=["pdf_path", "pdf_generated_at"])
    return ticket


def mark_emailed(*, ticket: Ticket) -> Ticket:
    ticket.emailed_at = timezone.now()
    ticket.save(update_fields=["emailed_at"])
    return ticket
