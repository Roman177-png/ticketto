from dataclasses import dataclass
from typing import Protocol, TypedDict

from django.conf import settings
from django.core.mail import EmailMessage


@dataclass(frozen=True, slots=True)
class Attachment:
    filename: str
    content: bytes
    mimetype: str


class SentMessage(TypedDict):
    to: str
    subject: str
    body: str
    attachments: list[Attachment]


class EmailSender(Protocol):
    def send(
        self, *, to: str, subject: str, body: str, attachments: list[Attachment] | None = None
    ) -> None: ...


class SMTPEmailSender:
    def send(
        self, *, to: str, subject: str, body: str, attachments: list[Attachment] | None = None
    ) -> None:
        message = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to],
        )
        for attachment in attachments or []:
            message.attach(attachment.filename, attachment.content, attachment.mimetype)
        message.send()


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent_messages: list[SentMessage] = []

    def send(
        self, *, to: str, subject: str, body: str, attachments: list[Attachment] | None = None
    ) -> None:
        self.sent_messages.append(
            {"to": to, "subject": subject, "body": body, "attachments": attachments or []}
        )

    def clear(self) -> None:
        self.sent_messages.clear()


fake_email_sender = FakeEmailSender()


def get_email_sender() -> EmailSender:
    if settings.EMAIL_SENDER_BACKEND == "fake":
        return fake_email_sender
    return SMTPEmailSender()
