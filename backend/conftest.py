import pytest
from django.core.cache import cache

from apps.common.email import fake_email_sender


@pytest.fixture(autouse=True)
def _clear_fake_email_sender() -> None:
    fake_email_sender.clear()


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    # Throttle counters live in the default cache; without this, request counts
    # from one test's login/register calls bleed into the next test's.
    cache.clear()
