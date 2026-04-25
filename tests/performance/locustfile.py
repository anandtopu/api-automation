"""Locust load-shape file.

Run interactively (with the Locust UI):
    uv run locust -f tests/performance/locustfile.py --host http://localhost:8000

Headless (for CI smoke-perf):
    uv run locust -f tests/performance/locustfile.py \
        --host http://localhost:8000 \
        --users 20 --spawn-rate 5 --run-time 30s --headless --only-summary

Designed to live alongside the functional suite so the same auth + factories
can be reused, demonstrating that perf code does NOT need to be a separate repo.
"""

from __future__ import annotations

from locust import HttpUser, between, task

from framework.config import settings
from framework.factories import UserCreateFactory


class ReadHeavyUser(HttpUser):
    """Mimics 90% read / 10% write traffic."""

    wait_time = between(0.5, 2.0)

    def on_start(self) -> None:
        # Mint a JWT once per virtual user.
        response = self.client.post(
            "/oauth/token",
            json={
                "username": settings.api_username,
                "password": settings.api_password.get_secret_value(),
            },
        )
        token = response.json()["access_token"]
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    @task(9)
    def list_users(self) -> None:
        self.client.get("/users", name="GET /users")

    @task(1)
    def create_user(self) -> None:
        payload = UserCreateFactory().model_dump()
        self.client.post("/users", json=payload, name="POST /users")
