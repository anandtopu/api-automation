"""Lesson 02 — pytest fixtures.

A fixture is a *named, reusable, lazily-evaluated* piece of setup. Tests
*request* fixtures by listing them as function parameters. The simplest
mental model:

    def my_fixture(): ...                       ← @BeforeEach in JUnit
    def test_x(my_fixture): ...                 ← test that needs it

Scope controls how often the setup runs:
    function (default)  → once per test
    class               → once per test class
    module              → once per file
    session             → once per pytest run

Java analogues:
    @BeforeEach   → function-scoped
    @BeforeAll    → session/module-scoped (with `autouse=True` for "always")
    DI containers → fixtures are pytest's DI

Why fixtures beat inheritance-based setup (TestNG style):
  * No "must extend BaseTest" coupling.
  * Multiple fixtures compose cleanly — a test can request 5 of them.
  * Teardown is in the same place as setup, separated only by `yield`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from framework.clients import ApiClient


# ── 1. A function-scoped fixture (the default scope) ──
@pytest.fixture
def fresh_client() -> Iterator[ApiClient]:
    """Created once per test that uses it. The yield-then-teardown pattern."""
    client = ApiClient()
    yield client  # test runs here
    client.close()  # teardown — even if the test failed


def test_uses_fresh_client(fresh_client: ApiClient) -> None:
    response = fresh_client.get("/health")
    assert response.status_code == 200


def test_each_test_gets_its_own(fresh_client: ApiClient) -> None:
    # Different ApiClient instance from the previous test, because scope='function'.
    assert fresh_client.timeout > 0


# ── 2. A session-scoped fixture (built once for the whole pytest run) ──
@pytest.fixture(scope="session")
def shared_client() -> Iterator[ApiClient]:
    """Use session scope when the setup is expensive AND immutable.

    Don't use it for mutable state — you'll create order-dependence between tests.
    """
    client = ApiClient()
    yield client
    client.close()


def test_uses_shared_client(shared_client: ApiClient) -> None:
    assert shared_client.get("/health").status_code == 200


# ── 3. Parametrized fixtures — one fixture, many flavors ──
@pytest.fixture(params=[1, 2])
def existing_user_id(request: pytest.FixtureRequest) -> int:
    """Tests requesting this fixture run twice — once with id=1, once with id=2."""
    return int(request.param)


def test_runs_for_each_seeded_user(shared_client: ApiClient, existing_user_id: int) -> None:
    response = shared_client.get(f"/users/{existing_user_id}")
    assert response.status_code == 200
