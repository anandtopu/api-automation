from __future__ import annotations

from pydantic import BaseModel


class ApiError(BaseModel):
    """Generic error envelope returned by the SUT for non-2xx responses."""

    error: str | None = None
    detail: str | None = None
