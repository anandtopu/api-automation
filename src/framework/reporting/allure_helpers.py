"""Allure helpers — thin wrappers so tests don't import allure directly.

Why bother? Two reasons:
  1. We can swap the reporter without rewriting tests.
  2. The wrappers degrade gracefully when allure isn't installed (rare, but
     happens in stripped-down environments).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

try:
    import allure

    _ALLURE = True
except ImportError:
    _ALLURE = False


@contextmanager
def api_step(title: str) -> Any:
    """Context-manager step. Renders as a collapsible block in Allure."""
    if _ALLURE:
        with allure.step(title):
            yield
    else:
        yield


def attach_json(data: Any, name: str) -> None:
    if not _ALLURE:
        return
    allure.attach(
        json.dumps(data, indent=2, default=str),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def epic(name: str) -> Callable[[Any], Any]:
    return allure.epic(name) if _ALLURE else (lambda f: f)


def feature(name: str) -> Callable[[Any], Any]:
    return allure.feature(name) if _ALLURE else (lambda f: f)


def story(name: str) -> Callable[[Any], Any]:
    return allure.story(name) if _ALLURE else (lambda f: f)
