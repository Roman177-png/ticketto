from typing import Protocol

from django.conf import settings
from django.core.mail import send_mail


class EmailSender(Protocol):
    def send(self, *, to: str, subject: str, body: str) -> None: ...


class SMTPEmailSender:
    def send(self, *, to: str, subject: str, body: str) -> None:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to],
        )


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent_messages: list[dict[str, str]] = []

    def send(self, *, to: str, subject: str, body: str) -> None:
        self.sent_messages.append({"to": to, "subject": subject, "body": body})

    def clear(self) -> None:
        self.sent_messages.clear()


fake_email_sender = FakeEmailSender()


def get_email_sender() -> EmailSender:
    if settings.EMAIL_SENDER_BACKEND == "fake":
        return fake_email_sender
    return SMTPEmailSender()
