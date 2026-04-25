"""Lesson 05 — Auth strategies.

The framework defines a tiny `AuthStrategy` protocol — anything with an
`apply(headers)` method satisfies it. Each concrete strategy implements
*one* auth scheme; the client doesn't care which one is plugged in.

Why a strategy pattern at all? Two reasons:
  1. The same client and the same test code work for every auth scheme.
  2. You can write a custom strategy in 5 lines if you have an unusual API.
"""

from __future__ import annotations

from framework.auth import ApiKeyAuth, AuthStrategy, BasicAuth, BearerAuth
from framework.clients import ApiClient
from framework.config import settings


# ── A custom strategy — that's all there is to it ──
class HeaderInjectingStrategy:
    """Drop-in custom strategy. Implement `apply(headers)` and you're done."""

    def __init__(self, header: str, value: str) -> None:
        self._header = header
        self._value = value

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        headers[self._header] = self._value
        return headers


def test_basic_auth() -> None:
    auth = BasicAuth(settings.api_username, settings.api_password.get_secret_value())
    with ApiClient(auth=auth) as c:
        assert c.get("/secure/basic").status_code == 200


def test_api_key_auth() -> None:
    auth = ApiKeyAuth(settings.api_key.get_secret_value())
    with ApiClient(auth=auth) as c:
        assert c.get("/secure/api-key").status_code == 200


def test_bearer_auth(bearer_token: str) -> None:
    auth = BearerAuth(bearer_token)
    with ApiClient(auth=auth) as c:
        assert c.get("/secure/bearer").status_code == 200


def test_custom_strategy_is_pluggable() -> None:
    auth: AuthStrategy = HeaderInjectingStrategy("X-API-Key", settings.api_key.get_secret_value())
    with ApiClient(auth=auth) as c:
        assert c.get("/secure/api-key").status_code == 200
