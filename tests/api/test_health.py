"""Smoke test — proves the SUT is up and the framework is wired."""

from __future__ import annotations

import pytest

from framework.clients import ApiClient
from framework.validators import assert_status, assert_that


@pytest.mark.smoke
def test_health_returns_ok(anon_client: ApiClient) -> None:
    response = anon_client.get("/health")

    assert_status(response, 200)
    assert_that(response.json()).is_equal_to({"status": "ok"})
    # Generous threshold — first request after boot can be slow under cold cache.
    assert_that(response.elapsed_ms).is_less_than(5000)


@pytest.mark.smoke
def test_correlation_id_is_propagated(anon_client: ApiClient) -> None:
    response = anon_client.get("/health", headers={"X-Correlation-Id": "smoke-cid-123"})
    assert response.headers["X-Correlation-Id"] == "smoke-cid-123"
