"""Lesson 07 — Async fan-out.

When does async earn its weight? When the test waits on N independent network
calls. The total wall-clock collapses from N*rtt to roughly 1*rtt.

When NOT to use async:
  * A test with one or two sequential calls — added complexity, zero speedup.
  * Code paths that are CPU-bound — async only helps with I/O.

Java parallel: CompletableFuture.allOf(...).join() with a virtual-thread
executor. The shape is the same; the syntax in Python is denser.
"""

from __future__ import annotations

import asyncio
import time

from framework.clients import AsyncApiClient


async def test_async_fanout_beats_sequential(async_client: AsyncApiClient) -> None:
    n = 10
    start = time.perf_counter()
    responses = await asyncio.gather(*(async_client.get("/users/1") for _ in range(n)))
    parallel_ms = (time.perf_counter() - start) * 1000

    assert all(r.status_code == 200 for r in responses)

    # Parallel total should be way less than the sum of individual elapsed times.
    sum_individual_ms = sum(r.elapsed_ms for r in responses)
    assert parallel_ms < sum_individual_ms * 0.7, (
        f"expected parallelism: parallel={parallel_ms:.1f}ms vs "
        f"sum_individual={sum_individual_ms:.1f}ms"
    )


async def test_async_with_bounded_concurrency(async_client: AsyncApiClient) -> None:
    """Use a Semaphore to cap concurrency — important for rate-limited APIs."""
    sem = asyncio.Semaphore(3)  # never more than 3 in flight

    async def bounded_get(uid: int) -> int:
        async with sem:
            r = await async_client.get(f"/users/{uid}")
            return r.status_code

    statuses = await asyncio.gather(*(bounded_get(uid) for uid in (1, 2, 1, 2, 1)))
    assert statuses == [200, 200, 200, 200, 200]
