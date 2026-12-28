import uuid

from apps.checkin.models import CheckIn
from apps.events.models import Event
from apps.tickets.models import Ticket


def get_check_in_by_client_scan_id(*, client_scan_id: uuid.UUID) -> CheckIn | None:
    return (
        CheckIn.objects.filter(client_scan_id=client_scan_id)
        .select_related("ticket__seat__row")
        .first()
    )


def get_accepted_check_in_for_ticket(*, ticket: Ticket) -> CheckIn | None:
    return CheckIn.objects.filter(ticket=ticket, result=CheckIn.Result.ACCEPTED).first()


def list_manifest_tickets_for_event(*, event: Event) -> list[Ticket]:
    return list(Ticket.objects.filter(event=event).only("id", "version", "status"))
