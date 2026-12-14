from collections.abc import Callable
from typing import Any

import pytest

from apps.events.models import Event
from apps.events.services import transition_event
from apps.inventory.models import EventSeat


@pytest.mark.django_db(transaction=True)
def test_publishing_event_generates_inventory(
    event: Event, django_capture_on_commit_callbacks: Callable[..., Any]
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        transition_event(event=event, to_status=Event.Status.PUBLISHED)

    assert EventSeat.objects.filter(event=event).count() == 2
