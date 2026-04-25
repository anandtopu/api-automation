"""Authentication coverage — one test per strategy, plus negative cases.

Negative tests deliberately use NoAuth on the client and pass bad creds via
headers, so the test can prove the *server* rejects them rather than the
client refusing to even send.
"""

from __future__ import annotations

import pytest

from framework.auth import ApiKeyAuth, BasicAuth, BearerAuth
from framework.clients import ApiClient
from framework.validators import assert_status, assert_that

pytestmark = pytest.mark.auth


# ── Positive ──


def test_basic_auth_accepts_valid_credentials(basic_auth: BasicAuth) -> None:
    with ApiClient(auth=basic_auth) as c:
        response = c.get("/secure/basic")
    assert_status(response, 200)
    assert_that(response.json()).is_equal_to({"hello": "admin", "auth": "basic"})


def test_api_key_auth_accepts_valid_key(api_key_auth: ApiKeyAuth) -> None:
    with ApiClient(auth=api_key_auth) as c:
        response = c.get("/secure/api-key")
    assert_status(response, 200)
    assert_that(response.json()["auth"]).is_equal_to("api-key")


def test_bearer_auth_accepts_minted_token(bearer_auth: BearerAuth) -> None:
    with ApiClient(auth=bearer_auth) as c:
        response = c.get("/secure/bearer")
    assert_status(response, 200)
    assert_that(response.json()["auth"]).is_equal_to("bearer")


# ── Negative ──


@pytest.mark.negative
@pytest.mark.parametrize(
    ("path", "headers", "reason"),
    [
        ("/secure/basic", {}, "missing Authorization header entirely"),
        ("/secure/basic", {"Authorization": "Basic bm9wZTpub3Bl"}, "wrong basic creds"),
        ("/secure/api-key", {}, "missing X-API-Key header"),
        ("/secure/api-key", {"X-API-Key": "wrong"}, "invalid API key"),
        ("/secure/bearer", {}, "missing Authorization header"),
        ("/secure/bearer", {"Authorization": "Bearer not-a-jwt"}, "malformed JWT"),
    ],
    ids=lambda v: v if isinstance(v, str) else "...",
)
def test_secure_endpoints_reject_bad_credentials(
    anon_client: ApiClient, path: str, headers: dict[str, str], reason: str
) -> None:
    response = anon_client.get(path, headers=headers)
    assert_that(response.status_code).described_as(reason).is_equal_to(401)
