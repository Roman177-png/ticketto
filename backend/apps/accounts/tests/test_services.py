import pytest

from apps.accounts.selectors import get_user_by_email, list_active_users
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError


@pytest.mark.django_db
def test_register_user_creates_an_active_user_with_hashed_password() -> None:
    user = register_user(email="Jane@Example.com", password="s3cret-pass")

    assert user.email == "Jane@example.com"
    assert user.is_active is True
    assert user.check_password("s3cret-pass") is True


@pytest.mark.django_db
def test_register_user_rejects_duplicate_email() -> None:
    register_user(email="jane@example.com", password="s3cret-pass")

    with pytest.raises(ConflictError):
        register_user(email="jane@example.com", password="other-pass")


@pytest.mark.django_db
def test_get_user_by_email_is_case_insensitive() -> None:
    register_user(email="jane@example.com", password="s3cret-pass")

    assert get_user_by_email(email="JANE@EXAMPLE.COM") is not None
    assert get_user_by_email(email="missing@example.com") is None


@pytest.mark.django_db
def test_list_active_users_excludes_inactive() -> None:
    active = register_user(email="active@example.com", password="s3cret-pass")
    inactive = register_user(email="inactive@example.com", password="s3cret-pass")
    inactive.is_active = False
    inactive.save(update_fields=["is_active"])

    emails = {user.email for user in list_active_users()}

    assert active.email in emails
    assert inactive.email not in emails
