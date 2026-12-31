import uuid

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.selectors import get_user_by_email
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.common.metrics import TICKETS_ISSUED_TOTAL
from apps.orders.models import Order
from apps.tickets.models import Ticket
from apps.tickets.selectors import get_ticket_by_id, list_tickets_for_order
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

    tickets = list(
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
    transaction.on_commit(lambda: TICKETS_ISSUED_TOTAL.inc(len(tickets)))
    return tickets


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


@transaction.atomic
def reissue_ticket_to(*, ticket: Ticket, new_owner: User) -> Ticket:
    """Bumps the version so any QR printed or emailed before this point stops
    verifying (Day 16's checkin flow rejects it as stale_version), then clears
    the issuance side-effect fields so a fresh PDF gets generated for the new
    owner instead of silently keeping the old file."""
    ticket = Ticket.objects.select_for_update(of=("self",)).get(id=ticket.id)
    ticket.owner = new_owner
    ticket.version += 1
    ticket.pdf_path = ""
    ticket.pdf_generated_at = None
    ticket.emailed_at = None
    ticket.save(
        update_fields=["owner", "version", "pdf_path", "pdf_generated_at", "emailed_at"]
    )
    return ticket


def transfer_ticket(*, ticket: Ticket, from_user: User, to_email: str) -> Ticket:
    if ticket.owner_id != from_user.id:
        raise PermissionDeniedError("You don't own this ticket.")
    if ticket.status != Ticket.Status.VALID:
        raise ValidationError("Only a valid ticket can be transferred.")

    recipient = get_user_by_email(email=to_email)
    if recipient is None:
        raise ValidationError("The recipient needs a Ticketo account first.")
    if recipient.id == from_user.id:
        raise ValidationError("You can't transfer a ticket to yourself.")

    ticket = reissue_ticket_to(ticket=ticket, new_owner=recipient)

    from apps.tickets.tasks import generate_ticket_pdf_task

    transaction.on_commit(lambda: generate_ticket_pdf_task.delay(str(ticket.id)))
    return ticket


def revoke_tickets_for_order(*, order_id: uuid.UUID | str) -> int:
    tickets = list(list_tickets_for_order(order_id=order_id).filter(status=Ticket.Status.VALID))
    if not tickets:
        return 0
    Ticket.objects.filter(id__in=[ticket.id for ticket in tickets]).update(
        status=Ticket.Status.REVOKED
    )
    return len(tickets)


def mark_pdf_generated(*, ticket: Ticket, pdf_path: str) -> Ticket:
    ticket.pdf_path = pdf_path
    ticket.pdf_generated_at = timezone.now()
    ticket.save(update_fields=["pdf_path", "pdf_generated_at"])
    return ticket


def mark_emailed(*, ticket: Ticket) -> Ticket:
    ticket.emailed_at = timezone.now()
    ticket.save(update_fields=["emailed_at"])
    return ticket
