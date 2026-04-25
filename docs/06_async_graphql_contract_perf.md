# Day 6 — Async, GraphQL, contract, performance

A breadth day. Skim each section; deep-dive whichever your real project needs.

---

## 1. Async with httpx

**Use async when:** your test fans out to N independent endpoints, or
simulates concurrent client behavior. The wall-clock collapses from N×rtt to
~1×rtt.

**Don't use async when:** the test makes 1–2 sequential calls. The added
complexity buys nothing.

### The shape

```python
async def test_concurrent_get_users(async_client):
    responses = await asyncio.gather(*(async_client.get("/users") for _ in range(10)))
    assert all(r.status_code == 200 for r in responses)
```

`pytest-asyncio` is configured with `asyncio_mode = "auto"` in
`pyproject.toml` — any `async def test_*` is auto-collected. No decorator
needed.

### Bounded concurrency

Fan-out without limits will slam rate-limited APIs. Use a semaphore:

```python
sem = asyncio.Semaphore(5)
async def bounded(uid):
    async with sem:
        return await async_client.get(f"/users/{uid}")
```

### Common async pitfalls

- **`async_client` fixture must be function-scoped.** httpx.AsyncClient binds
  to an event loop; pytest-asyncio creates a fresh loop per test.
- **Don't `await` something twice.** Coroutines are single-shot. If you need
  to retry, call the function again; don't reuse the awaited coroutine object.
- **`asyncio.gather(..., return_exceptions=True)`** if you want partial
  successes; `False` (default) raises on the first failure.

**Java parallel:** `CompletableFuture.allOf(...).join()` with a virtual
thread executor. Same shape; Python's syntax is denser.

---

## 2. GraphQL

We expose a `GraphQLClient` (`framework/clients/graphql_client.py`) that
wraps `ApiClient` so it gets the same auth, retry, logging, and Allure
attachment.

```python
result = graphql_client.execute(
    """
    query OneUser($id: Int!) {
      user(id: $id) { id name email }
    }
    """,
    variables={"id": 1},
)
assert result["data"]["user"]["name"] == "Alice"
```

### REST vs GraphQL test ergonomics

| | REST | GraphQL |
|---|------|---------|
| Endpoints | many | one (`POST /graphql`) |
| Status code on app errors | 4xx/5xx | 200 with `errors` array |
| Schema | OpenAPI / JSON Schema | The schema itself |
| Pagination | per-endpoint | per-query (`first:`, `after:`) |

A GraphQL test should always assert against `result["data"]` for success and
inspect `result["errors"]` for failures. Our client does
`raise_on_errors=True` by default so a query with errors blows up loudly.

### Sub-resource queries

The big GraphQL win in tests: ask for exactly the fields you assert against.
A change to an unrelated field on the same type won't break your test.

---

## 3. Contract testing with Pact

**The problem Pact solves:** integration tests verify *current state*. They
don't catch the moment a provider deploys a breaking change *between* your
runs. Pact does, by recording a consumer's expectations as a "pact" file the
provider must satisfy in CI.

We have a stub at `tests/contract/test_user_contract.py`. To enable for real:

1. `uv sync --extra contract`
2. Stand up a Pact broker (e.g. `pactfoundation/pact-broker` via docker-compose).
3. Remove the `pytest.mark.skip` on the test.
4. Run the test → generates `pacts/api-automation-framework-user-service.json`.
5. `pact-broker publish pacts/ --consumer-app-version=$GIT_SHA --broker-base-url=...`
6. The provider team verifies pacts in their own CI; broken changes fail
   their pipeline before yours.

**Java parallel:** `pact-jvm`. Same workflow, same mental model.

When to invest in contract testing:
- You consume internal services from a different team.
- You've been bitten by a silent breaking change.

When to skip:
- You only consume third-party public APIs (use mocks + their docs instead).
- Your team owns both ends — schema validation is enough.

---

## 4. Performance with Locust

Locust gives you write-once load tests in Python. Our `locustfile.py`
(`tests/performance/locustfile.py`) reuses the same factories and config the
functional tests use.

Interactive (with web UI):
```bash
uv run locust -f tests/performance/locustfile.py --host http://localhost:8000
# open http://localhost:8089
```

Headless (for CI):
```bash
uv run locust -f tests/performance/locustfile.py \
    --host http://localhost:8000 \
    --users 50 --spawn-rate 10 --run-time 60s --headless --only-summary \
    --csv build/locust
```

The CSV output is what CI should track over time — chart median + p95
latency to spot regressions.

### Perf vs functional tests

| Functional | Performance |
|------------|-------------|
| Asserts correctness | Asserts latency, throughput, error rate |
| Run on every PR | Run nightly or on perf-critical PRs |
| Strict assertions | SLO-shaped assertions (p95 < 500ms) |
| Pytest | Locust |

Don't try to bolt latency assertions onto functional pytest tests — they
flake under noisy CI. Use perf tests with proper warm-up + statistical
treatment.

---

## 5. End-of-day checklist

- [ ] You ran `pytest examples/07_advanced/ -v` and observed parallelism.
- [ ] You executed a GraphQL query via `GraphQLClient` against the SUT.
- [ ] You read enough of `tests/contract/test_user_contract.py` to recognize
      the consumer/provider/state shape.
- [ ] You ran the Locust headless command and looked at the CSV output.

**Tomorrow:** wiring it all into CI, Allure reporting, parallel execution,
and shipping the framework to your team.
