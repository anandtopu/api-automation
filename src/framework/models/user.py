from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Role = Literal["admin", "user"]


class _StrictBase(BaseModel):
    """Reject unknown fields by default — surfaces server-side schema drift fast.

    Equivalent to Jackson's `FAIL_ON_UNKNOWN_PROPERTIES = true`.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class UserCreate(_StrictBase):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    role: Role = "user"


class UserUpdate(_StrictBase):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    role: Role | None = None


class User(_StrictBase):
    id: int
    name: str
    email: EmailStr
    role: Role
