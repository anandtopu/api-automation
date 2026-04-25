"""Lesson 06 — Mocking external HTTP dependencies.

Two libraries cover 99% of real-world needs:
  * `responses`  → mocks `requests`-based code (sync)
  * `respx`      → mocks `httpx`-based code (sync OR async)

Pick the one matching the client your code uses. They have nearly identical APIs.

Anti-pattern: mocking the SUT itself. If you mock `/users/1` to return data
*about a user*, you've tested nothing — your "test" is now an assertion that
your mock equals your assertion. Mocks are for things you don't own.
"""

from __future__ import annotations

import responses
import respx
from httpx import Response

from framework.clients import ApiClient, AsyncApiClient


# ── responses (for `requests`) ──
@responses.activate
def test_mocks_a_third_party_via_responses() -> None:
    responses.get(
        "https://stripe.example/customers/cus_123",
        json={"id": "cus_123", "email": "x@y.z"},
        status=200,
    )

    with ApiClient(base_url="https://stripe.example") as c:
        body = c.get("/customers/cus_123").json()

    assert body == {"id": "cus_123", "email": "x@y.z"}
    assert len(responses.calls) == 1  # mock asserts call count too


# ── respx (for `httpx`) ──
async def test_mocks_a_third_party_via_respx() -> None:
    with respx.mock(base_url="https://stripe.example") as router:
        router.get("/customers/cus_123").mock(return_value=Response(200, json={"id": "cus_123"}))

        async with AsyncApiClient(base_url="https://stripe.example") as c:
            body = (await c.get("/customers/cus_123")).json()

        assert body["id"] == "cus_123"
