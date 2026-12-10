from django.db import transaction

from apps.accounts.models import User
from apps.accounts.selectors import get_user_by_email
from apps.common.exceptions import ConflictError


@transaction.atomic
def register_user(*, email: str, password: str, first_name: str = "", last_name: str = "") -> User:
    if get_user_by_email(email=email) is not None:
        raise ConflictError(f"A user with email {email!r} already exists")

    return User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
