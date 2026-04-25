"""JSON Schema validation.

Two flavors:
  * `validate_schema(payload, schema_dict)` — direct, when the caller has the schema.
  * `validate_response_schema(response, "user.json")` — load by name from `tests/data/schemas`.

We use `Draft202012Validator` so we can collect *all* errors, not bail at the
first failure — much friendlier than the default `validate()` for diagnosing
broken responses.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from framework.clients.api_client import ApiResponse

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "tests" / "data" / "schemas"


def load_schema(name: str) -> dict[str, Any]:
    """Load `tests/data/schemas/<name>` (file extension required)."""
    path = SCHEMA_DIR / name
    if not path.exists():
        raise FileNotFoundError(
            f"schema {name!r} not found under {SCHEMA_DIR} — did you create it?"
        )
    with path.open() as fh:
        return json.load(fh)  # type: ignore[no-any-return]


def validate_schema(instance: Any, schema: dict[str, Any]) -> None:
    """Raise ValidationError listing every rule that failed (not just the first)."""
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    if not errors:
        return
    summary = "\n".join(
        f"  - {'.'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in errors
    )
    raise ValidationError(f"{len(errors)} schema violation(s):\n{summary}")


def validate_response_schema(response: ApiResponse, schema_name: str) -> None:
    """Convenience wrapper — loads the schema and validates `response.json()`."""
    validate_schema(response.json(), load_schema(schema_name))
