"""Consumer-driven contract test stub.

We deliberately keep this minimal — full Pact setup needs a broker, a provider
state handler, and CI plumbing. The point of this file is to *show the shape*
of a contract test so a Java dev recognizes the equivalent of pact-jvm.

To run a real Pact suite:
  1. `uv sync --extra contract`
  2. Start a Pact broker (e.g. docker-compose with pactfoundation/pact-broker)
  3. Re-enable the body of test_user_contract by removing the skip marker
  4. Publish the generated pact in pacts/ to your broker via `pact-broker publish`
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.skip(reason="Pact stack not provisioned in this sandbox.")


def test_user_get_contract() -> None:
    from pact import Consumer, Provider  # type: ignore[import-not-found]  # noqa: PLC0415

    pact = Consumer("api-automation-framework").has_pact_with(
        Provider("user-service"), pact_dir="./pacts"
    )
    pact.given("user 1 exists").upon_receiving("a request for user 1").with_request(
        method="GET", path="/users/1"
    ).will_respond_with(
        200,
        body={"id": 1, "name": "Alice", "email": "alice@example.com", "role": "admin"},
    )

    with pact:
        import requests  # noqa: PLC0415

        response = requests.get(f"{pact.uri}/users/1", timeout=5)
        assert response.status_code == 200
