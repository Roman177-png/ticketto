from apps.common.email import Attachment, get_email_sender
from apps.common.storage import get_file_storage
from apps.orders.selectors import get_order_by_id
from apps.tickets.pdf import render_ticket_pdf
from apps.tickets.selectors import get_ticket_by_id
from apps.tickets.services import issue_tickets_for_order, mark_emailed, mark_pdf_generated
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="tickets.issue_tickets_for_order", **_TASK_OPTIONS)
def issue_tickets_for_order_task(order_id: str) -> None:
    order = get_order_by_id(order_id=order_id)
    if order is None:
        return

    tickets = issue_tickets_for_order(order=order)
    for ticket in tickets:
        generate_ticket_pdf_task.delay(str(ticket.id))


@app.task(name="tickets.generate_ticket_pdf", **_TASK_OPTIONS)
def generate_ticket_pdf_task(ticket_id: str) -> None:
    ticket = get_ticket_by_id(ticket_id=ticket_id)
    if ticket is None:
        return

    pdf_bytes = render_ticket_pdf(ticket=ticket)
    pdf_path = f"tickets/{ticket.id}.pdf"
    get_file_storage().save(path=pdf_path, content=pdf_bytes)
    mark_pdf_generated(ticket=ticket, pdf_path=pdf_path)

    send_ticket_email_task.delay(str(ticket.id))


@app.task(name="tickets.send_ticket_email", **_TASK_OPTIONS)
def send_ticket_email_task(ticket_id: str) -> None:
    ticket = get_ticket_by_id(ticket_id=ticket_id)
    if ticket is None or not ticket.pdf_path:
        return

    pdf_bytes = get_file_storage().read(path=ticket.pdf_path)
    get_email_sender().send(
        to=ticket.owner.email,
        subject=f"Your ticket for {ticket.event.name}",
        body=f"Your ticket for {ticket.event.name} is attached as a PDF.",
        attachments=[
            Attachment(
                filename=f"ticket-{ticket.id}.pdf",
                content=pdf_bytes,
                mimetype="application/pdf",
            )
        ],
    )
    mark_emailed(ticket=ticket)
