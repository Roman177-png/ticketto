import uuid

import pytest

from apps.inventory.tasks import generate_event_inventory_task


@pytest.mark.django_db
def test_generate_inventory_task_noops_for_missing_event() -> None:
    generate_event_inventory_task(str(uuid.uuid4()))
