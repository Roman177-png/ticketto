import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.organizations.models import Organization
from apps.organizations.services import create_organization


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.fixture
def organization(owner: User) -> Organization:
    return create_organization(owner=owner, name="Acme Events")
