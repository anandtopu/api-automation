"""Shared retry policy.

We use tenacity for both sync and async clients so retry semantics are
identical. We deliberately do NOT retry 4xx — those mean the test sent a bad
request and retrying just hides the bug. Only network errors and 5xx retry.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

import requests
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from framework.utils import get_logger

T = TypeVar("T")
log = get_logger(__name__)


_RETRYABLE_STATUS = {408, 425, 429, 500, 502, 503, 504}


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, requests.ConnectionError | requests.Timeout):
        return True
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code in _RETRYABLE_STATUS
    # httpx errors are class-checked by name to avoid an httpx import here
    name = exc.__class__.__name__
    return name in {"ConnectError", "ReadTimeout", "ConnectTimeout", "RemoteProtocolError"}


def _log_attempt(state: RetryCallState) -> None:
    if state.attempt_number > 1 and state.outcome is not None:
        log.warning(
            "retrying api call",
            attempt=state.attempt_number,
            after_exception=str(state.outcome.exception()),
        )


def with_retries(
    max_attempts: int,
    backoff_seconds: float,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator factory — wraps a callable with our retry policy."""
    decorator: Callable[[Callable[..., T]], Callable[..., T]] = retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=backoff_seconds, min=backoff_seconds, max=10.0),
        retry=retry_if_exception(_is_retryable),
        before_sleep=_log_attempt,
        reraise=True,
    )
    return decorator


__all__: list[Any] = ["with_retries"]
