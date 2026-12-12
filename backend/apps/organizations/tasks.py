from django.conf import settings

from apps.common.email import get_email_sender
from apps.organizations.models import Invitation
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="organizations.send_invitation_email", **_TASK_OPTIONS)
def send_invitation_email(invitation_id: str) -> None:
    invitation = Invitation.objects.filter(id=invitation_id).select_related("organization").first()
    if invitation is None:
        return

    link = f"{settings.FRONTEND_URL}/invitations/accept?token={invitation.token}"

    get_email_sender().send(
        to=invitation.email,
        subject=f"You've been invited to join {invitation.organization.name} on Ticketo",
        body=(
            f"You've been invited to join {invitation.organization.name} as {invitation.role}.\n\n"
            f"Accept the invitation:\n\n{link}\n\n"
            "If you weren't expecting this, you can ignore this email."
        ),
    )
