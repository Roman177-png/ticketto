import io

import qrcode
from reportlab.lib.pagesizes import A6
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from apps.tickets.models import Ticket
from apps.tickets.services import qr_payload_for


def render_ticket_pdf(*, ticket: Ticket) -> bytes:
    qr_image = qrcode.make(qr_payload_for(ticket=ticket))
    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    pdf_buffer = io.BytesIO()
    width, height = A6
    pdf = canvas.Canvas(pdf_buffer, pagesize=A6)

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(10 * mm, height - 15 * mm, ticket.event.name)

    pdf.setFont("Helvetica", 9)
    venue = ticket.event.venue
    pdf.drawString(10 * mm, height - 22 * mm, f"{venue.name}, {venue.city}")
    pdf.drawString(10 * mm, height - 28 * mm, ticket.event.starts_at.strftime("%Y-%m-%d %H:%M UTC"))

    seat = ticket.seat
    label = f"Row {seat.row.name}, Seat {seat.label}" if seat else "General admission"
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(10 * mm, height - 40 * mm, label)

    pdf.drawImage(ImageReader(qr_buffer), width - 45 * mm, 8 * mm, width=35 * mm, height=35 * mm)

    pdf.setFont("Helvetica", 7)
    pdf.drawString(10 * mm, 8 * mm, str(ticket.id))

    pdf.showPage()
    pdf.save()
    return pdf_buffer.getvalue()
