"""Structured logging.

Two render modes, picked by `log_json` in settings:
    false → pretty Rich logs for local dev (colors, key=value)
    true  → JSON lines for CI / log aggregators

Both modes share the same processor pipeline so message structure is identical.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog
from rich.logging import RichHandler

from framework.config import settings
from framework.utils.correlation import current_correlation_id

# Mutable single-element list keeps idempotency without a `global` statement.
_CONFIGURED: list[bool] = [False]


def _add_correlation_id(_, __, event_dict: dict[str, Any]) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    event_dict.setdefault("correlation_id", current_correlation_id())
    return event_dict


def _configure() -> None:
    if _CONFIGURED[0]:
        return

    level = getattr(logging, settings.log_level)
    timestamper = structlog.processors.TimeStamper(fmt="iso")

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        timestamper,
        _add_correlation_id,
    ]

    if settings.log_json:
        renderer: Any = structlog.processors.JSONRenderer()
        handler: logging.Handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)
        handler = RichHandler(rich_tracebacks=True, show_time=False, show_path=False)
        handler.setFormatter(logging.Formatter("%(message)s"))

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    logging.basicConfig(level=level, handlers=[handler], format="%(message)s", force=True)
    _CONFIGURED[0] = True


def get_logger(name: str | None = None) -> Any:
    """Return a structured logger. Idempotent — safe to call from anywhere.

    Return-typed as Any because structlog ships no stubs; the runtime type is
    `structlog.stdlib.BoundLogger` but mypy cannot verify that.
    """
    _configure()
    return structlog.get_logger(name) if name else structlog.get_logger()
