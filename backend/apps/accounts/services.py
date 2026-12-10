from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction

from apps.accounts.models import User
from apps.accounts.selectors import get_user_by_email, get_user_by_id
from apps.accounts.tasks import send_password_reset_email, send_verification_email
from apps.accounts.tokens import decode_uid, email_verification_token
from apps.common.exceptions import ConflictError, ValidationError


@transaction.atomic
def register_user(*, email: str, password: str, first_name: str = "", last_name: str = "") -> User:
    if get_user_by_email(email=email) is not None:
        raise ConflictError(f"A user with email {email!r} already exists")

    validate_password(password)

    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
    transaction.on_commit(lambda: send_verification_email.delay(str(user.id)))
    return user


def verify_email(*, uid: str, token: str) -> User:
    user = _resolve_user_from_uid(uid)
    if user is None or not email_verification_token.check_token(user, token):
        raise ValidationError("This verification link is invalid or has expired.")

    user.is_email_verified = True
    user.save(update_fields=["is_email_verified"])
    return user


def request_password_reset(*, email: str) -> None:
    user = get_user_by_email(email=email)
    if user is not None and user.is_active:
        transaction.on_commit(lambda: send_password_reset_email.delay(str(user.id)))


@transaction.atomic
def reset_password(*, uid: str, token: str, new_password: str) -> User:
    user = _resolve_user_from_uid(uid)
    if user is None or not default_token_generator.check_token(user, token):
        raise ValidationError("This password reset link is invalid or has expired.")

    validate_password(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password"])
    return user


def _resolve_user_from_uid(uid: str) -> User | None:

    try:
        user_id = decode_uid(uid)
    except (ValueError, TypeError):
        return None
    return get_user_by_id(user_id=user_id)
