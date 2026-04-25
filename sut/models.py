"""Pydantic models for the SUT's request/response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    role: Literal["admin", "user"] = "user"


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    role: Literal["admin", "user"] | None = None


class User(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: Literal["admin", "user"]


class PostCreate(BaseModel):
    author_id: int
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)


class Post(BaseModel):
    id: int
    author_id: int
    title: str
    body: str


class TokenRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int = 3600


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
