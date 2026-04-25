"""Assertion helpers.

We re-export `assert_that` from assertpy so Java devs get a familiar fluent
API (Hamcrest / AssertJ feel). Plus two HTTP-specific helpers that wrap the
common "did the request succeed?" pattern with a useful failure message.
"""

from __future__ import annotations

from assertpy import assert_that as _assert_that

from framework.clients.api_client import ApiResponse
from framework.clients.exceptions import ApiHttpError

assert_that = _assert_that  # re-export


def assert_status(response: ApiResponse, expected: int | tuple[int, ...]) -> None:
    """Assert response status with a body-included failure message."""
    allowed = (expected,) if isinstance(expected, int) else expected
    if response.status_code in allowed:
        return
    try:
        body = response.json()
    except Exception:
        body = response.text[:500]
    raise ApiHttpError(
        status_code=response.status_code,
        method=response.request_method,
        url=response.request_url,
        body=body,
        message=(
            f"expected status in {allowed}, got {response.status_code} for "
            f"{response.request_method} {response.request_url}\nbody: {body!r}"
        ),
    )


def assert_response_ok(response: ApiResponse) -> None:
    """Shorthand for any 2xx."""
    if 200 <= response.status_code < 300:
        return
    assert_status(response, tuple(range(200, 300)))
