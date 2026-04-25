"""Lesson 04 — Typed responses with Pydantic.

A test that does `response.json()["nesetd"]["fild"]` will lie to you the day
the API renames that field. Validating responses against a Pydantic model
turns silent drift into a loud failure.

Mental model — Pydantic v2 ≈ Jackson + JSR-380 (Bean Validation) in one:
  * Field types are enforced (`int`, `EmailStr`, `Literal[...]`).
  * `extra="forbid"` rejects unknown fields → catches API drift early.
  * Errors are *aggregated* — you see every problem, not just the first.

Tradeoff: stricter models mean MORE breakages when the API legitimately adds
fields. Use `extra="ignore"` or `extra="allow"` for response models that are
expected to grow new fields you don't care about. We use `forbid` here because
catching schema drift is the higher-value behavior in tests.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from framework.clients import ApiClient
from framework.models import User


def test_response_parses_into_typed_model(anon_client: ApiClient) -> None:
    raw = anon_client.get("/users/1", expect_status=200).json()

    # One line — full validation + IDE autocomplete on every field downstream.
    user = User.model_validate(raw)

    assert user.id == 1
    assert user.role in {"admin", "user"}
    assert "@" in user.email  # EmailStr already validated this — belt-and-braces


def test_validation_aggregates_errors() -> None:
    bad = {"id": "not-an-int", "name": "", "email": "not-an-email", "role": "ghost"}
    with pytest.raises(ValidationError) as excinfo:
        User.model_validate(bad)

    # Pydantic reports EVERY field that failed — much friendlier debug experience.
    error_str = str(excinfo.value)
    assert "id" in error_str
    assert "email" in error_str
    assert "role" in error_str


def test_unknown_fields_are_rejected() -> None:
    """Surfaces server-side schema drift the moment a new field appears."""
    payload = {"id": 1, "name": "x", "email": "x@y.z", "role": "user", "newField": "oops"}
    with pytest.raises(ValidationError):
        User.model_validate(payload)
