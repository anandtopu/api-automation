"""Framework-specific exceptions.

Why a custom hierarchy at all? So tests can `pytest.raises(ApiHttpError)` and
get the *same* exception type whether the underlying client is `requests` or
`httpx`. Without it, tests would have to know which library they're testing.
"""

from __future__ import annotations

from typing import Any


class ApiClientError(Exception):
    """Base class for anything raised by the framework's HTTP clients."""


class ApiTimeoutError(ApiClientError):
    """Wraps connect / read timeouts from either requests or httpx."""


class ApiHttpError(ApiClientError):
    """Raised for non-2xx responses when `raise_for_status=True` is requested."""

    def __init__(
        self,
        status_code: int,
        method: str,
        url: str,
        body: Any = None,
        message: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.method = method
        self.url = url
        self.body = body
        super().__init__(message or f"{method} {url} → {status_code}: {body!r}")
