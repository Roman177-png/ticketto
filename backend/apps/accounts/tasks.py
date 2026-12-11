from django.conf import settings
from django.contrib.auth.tokens import default_token_generator

from apps.accounts.selectors import get_user_by_id
from apps.accounts.tokens import email_verification_token, encode_uid
from apps.common.email import get_email_sender
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="accounts.send_verification_email", **_TASK_OPTIONS)
def send_verification_email(user_id: str) -> None:
    user = get_user_by_id(user_id=user_id)
    if user is None:
        return

    uid = encode_uid(user)
    token = email_verification_token.make_token(user)
    link = f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"

    get_email_sender().send(
        to=user.email,
        subject="Confirm your Ticketo account",
        body=(
            f"Confirm your email address:\n\n{link}\n\n"
            "If you didn't create this account, ignore this email."
        ),
    )


@app.task(name="accounts.send_password_reset_email", **_TASK_OPTIONS)
def send_password_reset_email(user_id: str) -> None:
    user = get_user_by_id(user_id=user_id)
    if user is None:
        return

    uid = encode_uid(user)
    token = default_token_generator.make_token(user)
    link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"

    get_email_sender().send(
        to=user.email,
        subject="Reset your Ticketo password",
        body=f"Reset your password:\n\n{link}\n\nIf you didn't request this, ignore this email.",
    )
