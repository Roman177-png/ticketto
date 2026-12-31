"""Load test for Day 20: 500 simulated buyers racing for 100 seats on one event.

Run `python manage.py seed_load_test` inside the backend container first and save
its JSON output to seed.json next to this file, then run locust headless, e.g.:

    locust -f locustfile.py --host http://localhost:8000 \
        --users 500 --spawn-rate 50 --run-time 90s --headless \
        --csv docs/load-test --html docs/load-test-report.html

Each simulated user acts as one of the 500 seeded buyers, pre-authenticated with a
JWT minted directly by the seed command (not through POST /api/auth/login/, which
is deliberately throttled to 10/min per IP against credential stuffing — a limit
this test isn't exercising, since every simulated user shares one IP here). Each
then tries to hold one randomly chosen seat out of the 100 available. Only one
user can ever win a given seat — the rest get a 409 from `SeatUnavailableError`,
which this script counts as an expected, non-failing outcome rather than an error.
"""

import json
import random
from pathlib import Path

from locust import HttpUser, between, task
from locust.exception import StopUser

SEED = json.loads((Path(__file__).parent / "seed.json").read_text())
EVENT_ID = SEED["event_id"]
SEAT_IDS = SEED["seat_ids"]
BUYER_EMAILS = iter(SEED["buyer_emails"])
TOKENS = SEED["tokens"]
_emails_lock_free_iterator = BUYER_EMAILS  # one email per simulated user, assigned on_start


class BuyerUser(HttpUser):
    wait_time = between(1, 2)

    def on_start(self) -> None:
        try:
            self.email = next(_emails_lock_free_iterator)
        except StopIteration:
            self.email = random.choice(SEED["buyer_emails"])
        self.token = TOKENS[self.email]

    @task
    def buy_a_seat(self) -> None:
        # Each simulated buyer gets exactly one attempt — this models "500 users
        # attack 100 seats" as a single wave, not 500 users retrying forever.
        try:
            self._attempt_purchase()
        finally:
            raise StopUser()

    def _attempt_purchase(self) -> None:
        if not self.token:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        seat_id = random.choice(SEAT_IDS)

        hold_response = self.client.post(
            f"/api/events/{EVENT_ID}/seat-holds/",
            json={"seat_ids": [seat_id]},
            headers=headers,
            name="/api/events/[id]/seat-holds/ (hold)",
        )
        if hold_response.status_code == 409:
            # Expected: someone else already has this seat. Not a failure.
            return
        if hold_response.status_code != 201:
            return

        hold_id = hold_response.json()["id"]

        order_response = self.client.post(
            "/api/orders/",
            json={"hold_id": hold_id},
            headers=headers,
            name="/api/orders/ (create)",
        )
        if order_response.status_code != 201:
            return

        order_id = order_response.json()["id"]
        self.client.post(
            f"/api/orders/{order_id}/checkout/",
            headers=headers,
            name="/api/orders/[id]/checkout/",
        )
