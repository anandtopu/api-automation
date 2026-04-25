"""Async tests — fire many requests concurrently and verify scaling.

Use the async client when test runtime matters (e.g. fanning out across
1000 entities). A simple GET should NOT be async — that's overkill.
"""

from __future__ import annotations

import asyncio

import pytest

from framework.clients import AsyncApiClient
from framework.validators import assert_that

pytestmark = pytest.mark.async_api


async def test_concurrent_get_users(async_client: AsyncApiClient) -> None:
    # Fire 10 GETs in parallel; total wall-clock should be ~ one round-trip,
    # not 10x. We assert correctness, not strictly the timing.
    responses = await asyncio.gather(*(async_client.get("/users") for _ in range(10)))

    statuses = [r.status_code for r in responses]
    assert_that(statuses).is_equal_to([200] * 10)


async def test_async_handles_mixed_results(async_client: AsyncApiClient) -> None:
    # Demonstrates how to await a heterogeneous batch and partition results.
    coros = [
        async_client.get("/users/1"),
        async_client.get("/users/99999"),
        async_client.get("/users/2"),
    ]
    results = await asyncio.gather(*coros, return_exceptions=False)
    statuses = [r.status_code for r in results]
    assert statuses == [200, 404, 200]


async def test_async_close_is_required(bearer_auth) -> None:  # type: ignore[no-untyped-def]
    """Demonstrate the async-context-manager pattern (preferred over manual close)."""
    async with AsyncApiClient(auth=bearer_auth) as c:
        r = await c.get("/health")
        assert r.status_code == 200
    # On exit the underlying httpx client is closed; further calls would error.
