"""Correlation IDs.

Every outbound HTTP call gets `X-Correlation-Id`. The current value lives in a
contextvar so it propagates across async boundaries without manual plumbing.
Tests can grep server logs for the same id to follow a request end-to-end.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar

_current_id: ContextVar[str | None] = ContextVar("correlation_id", default=None)


def new_correlation_id() -> str:
    """Generate a fresh id and bind it to the current context."""
    cid = uuid.uuid4().hex
    _current_id.set(cid)
    return cid


def current_correlation_id() -> str:
    """Return the current id, generating one lazily if none is set."""
    cid = _current_id.get()
    return cid if cid is not None else new_correlation_id()
