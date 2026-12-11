import uuid

from django.db.models import QuerySet

from apps.accounts.models import User


def get_user_by_email(*, email: str) -> User | None:
    return User.objects.filter(email__iexact=email).first()


def get_user_by_id(*, user_id: uuid.UUID | str) -> User | None:
    return User.objects.filter(pk=user_id).first()


def list_active_users() -> QuerySet[User]:
    return User.objects.filter(is_active=True).only(
        "id", "email", "first_name", "last_name", "created_at"
    )
