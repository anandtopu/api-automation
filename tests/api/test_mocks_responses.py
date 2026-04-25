"""Showcasing `responses` — mocking a *third-party* dependency at the HTTP layer.

When your SUT depends on an external service you don't control (Stripe, a
partner API, etc.), you usually do NOT want your test suite to actually call
it. `responses` intercepts `requests` calls and returns whatever you stub.

Real-world rule of thumb:
  * Mock external dependencies you don't own.
  * DO NOT mock the SUT itself — that turns integration tests into useless
    tautologies. Always hit the real SUT for tests that exist to catch
    integration issues.
"""

from __future__ import annotations

import pytest
import responses

from framework.clients import ApiClient
from framework.validators import assert_status


@responses.activate
def test_external_dependency_is_mocked() -> None:
    responses.get(
        "https://example.com/widgets/42",
        json={"id": 42, "name": "stub-widget"},
        status=200,
    )

    client = ApiClient(base_url="https://example.com")
    try:
        response = client.get("/widgets/42")
    finally:
        client.close()

    assert_status(response, 200)
    assert response.json() == {"id": 42, "name": "stub-widget"}
    assert len(responses.calls) == 1


@responses.activate
def test_mock_can_simulate_failure_modes() -> None:
    # Useful for testing the framework's own retry/error handling.
    responses.get("https://example.com/widgets", status=503)

    client = ApiClient(base_url="https://example.com", max_retries=0)
    try:
        response = client.get("/widgets")
    finally:
        client.close()

    assert response.status_code == 503


def test_responses_must_be_activated() -> None:
    # Sanity check: RequestsMock raises AssertionError on unfulfilled stubs at exit.
    with pytest.raises(AssertionError, match="Not all requests"), responses.RequestsMock() as rsps:
        rsps.get("https://example.com/x", json={})
        # No call made — the context manager raises on unfulfilled stubs.
