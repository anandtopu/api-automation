"""Auth strategy contract.

A strategy is just "given a dict of headers, mutate them so the request is
authenticated." Keeping the contract this small means the same strategies work
for both `requests` and `httpx` (sync and async).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class AuthStrategy(Protocol):
    """Anything callable as `strategy(headers)` and returning the mutated dict."""

    def apply(self, headers: dict[str, str]) -> dict[str, str]: ...


class NoAuth:
    """Default no-op strategy. Useful for open endpoints and explicit-negative tests."""

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        return headers
