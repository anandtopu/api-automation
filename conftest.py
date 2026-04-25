"""Top-level fixtures shared by every test module.

The conftest.py hierarchy is pytest's most-loved feature once you grok it:
    tests/conftest.py             ← shared by every test (this file)
    tests/api/conftest.py         ← shared by tests under tests/api/
    tests/api/test_users.py       ← test-local fixtures live here

This is the Python analogue of TestNG's `@BeforeSuite` + class-level
`@BeforeClass` setup hierarchies, but with two big wins:
  1. Fixtures are *requested* by name, not inherited — no parent coupling.
  2. Scope (function / class / module / session) is per-fixture, not per-suite.
"""

from __future__ import annotations

import socket
import time
from collections.abc import Generator

import pytest

from framework.auth import ApiKeyAuth, BasicAuth, BearerAuth, OAuth2Auth
from framework.clients import ApiClient, AsyncApiClient, GraphQLClient
from framework.config import settings
from framework.utils import get_logger, new_correlation_id

log = get_logger(__name__)

# ── Hooks ──────────────────────────────────────────────────────────────────


def pytest_configure(config: pytest.Config) -> None:
    """Surface the active environment in CI logs and ensure logging is up."""
    log.info("test session starting", env=settings.app_env, base_url=str(settings.api_base_url))


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Mark anything in tests/contract/ as `contract`, and slow tests as such automatically."""
    for item in items:
        path_str = str(item.path)
        if "/contract/" in path_str.replace("\\", "/"):
            item.add_marker(pytest.mark.contract)
        if "/performance/" in path_str.replace("\\", "/"):
            item.add_marker(pytest.mark.slow)


# ── Pre-flight ─────────────────────────────────────────────────────────────


def _wait_for_port(host: str, port: int, timeout: float = 10.0) -> bool:
    """Poll a TCP port until something accepts. Used to fail fast if SUT is down."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.2)
    return False


@pytest.fixture(scope="session", autouse=True)
def _sut_must_be_up() -> None:
    """Hard-fail every test up front if the SUT isn't reachable.

    Better than 100 timeout failures with confusing stack traces.
    """
    url = settings.api_base_url
    host, port = url.host or "localhost", url.port or 80
    if not _wait_for_port(host, port, timeout=10):
        pytest.exit(
            f"SUT at {host}:{port} is not reachable. Start it with `make sut-up` "
            f"or `make sut-docker` before running tests.",
            returncode=2,
        )


# ── Per-test correlation id ────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _correlation_id(request: pytest.FixtureRequest) -> Generator[str, None, None]:
    """Assign a fresh id per test so logs/server traces can be correlated."""
    cid = new_correlation_id()
    log.info("test.start", test=request.node.nodeid, correlation_id=cid)
    yield cid
    log.info("test.end", test=request.node.nodeid, correlation_id=cid)


# ── Auth strategies ────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def basic_auth() -> BasicAuth:
    return BasicAuth(settings.api_username, settings.api_password.get_secret_value())


@pytest.fixture(scope="session")
def api_key_auth() -> ApiKeyAuth:
    return ApiKeyAuth(settings.api_key.get_secret_value())


@pytest.fixture(scope="session")
def oauth2_auth() -> OAuth2Auth:
    """Session-scoped so the token is fetched once and reused — typical real-world pattern."""
    return OAuth2Auth(
        token_url=str(settings.oauth_token_url),
        client_id=settings.oauth_client_id,
        client_secret=settings.oauth_client_secret.get_secret_value(),
        username=settings.api_username,
        password=settings.api_password.get_secret_value(),
    )


@pytest.fixture(scope="session")
def bearer_token(oauth2_auth: OAuth2Auth) -> str:
    """Mint a JWT via the OAuth strategy's first call."""
    headers: dict[str, str] = {}
    oauth2_auth.apply(headers)
    return headers["Authorization"].removeprefix("Bearer ")


@pytest.fixture(scope="session")
def bearer_auth(bearer_token: str) -> BearerAuth:
    return BearerAuth(bearer_token)


# ── HTTP clients ───────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def anon_client() -> Generator[ApiClient, None, None]:
    with ApiClient() as c:
        yield c


@pytest.fixture(scope="session")
def auth_client(bearer_auth: BearerAuth) -> Generator[ApiClient, None, None]:
    with ApiClient(auth=bearer_auth) as c:
        yield c


@pytest.fixture
async def async_client(bearer_auth: BearerAuth) -> AsyncApiClient:
    """Function-scoped (the default) because httpx.AsyncClient binds to an event loop."""
    return AsyncApiClient(auth=bearer_auth)


@pytest.fixture(scope="session")
def graphql_client(bearer_auth: BearerAuth) -> Generator[GraphQLClient, None, None]:
    client = GraphQLClient(auth=bearer_auth)
    yield client
    client.close()


# ── Test isolation ─────────────────────────────────────────────────────────


@pytest.fixture
def clean_state(auth_client: ApiClient) -> Generator[None, None, None]:
    """Wipe + reseed before AND after each test that opts in.

    Use this when a test mutates global state and you want a deterministic baseline.
    Most tests don't need it — designing tests to be order-independent is preferable
    to leaning on resets.
    """
    auth_client.post("/admin/reset", with_auth=False, expect_status=204)
    yield
    auth_client.post("/admin/reset", with_auth=False, expect_status=204)
