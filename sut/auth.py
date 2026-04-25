"""SUT auth — supports three styles so the framework can demo each strategy.

1. Basic auth     (admin:changeme)
2. API key        (header `X-API-Key: local-dev-key`)
3. Bearer JWT     (POST /oauth/token to mint, then `Authorization: Bearer <jwt>`)

This is intentionally minimal — it is *not* a security reference. Don't copy it.
"""

from __future__ import annotations

import base64
import secrets
import time
from typing import Any

import jwt
from fastapi import Header, HTTPException, status

# Hardcoded creds — fine for a local sandbox SUT.
VALID_USERNAME = "admin"
VALID_PASSWORD = "changeme"
VALID_API_KEY = "local-dev-key"
JWT_SECRET = secrets.token_hex(32)  # rotates each boot — that's intentional for tests
JWT_ALGO = "HS256"
JWT_TTL_SECONDS = 3600


def issue_token(username: str, password: str) -> dict[str, Any]:
    if username != VALID_USERNAME or password != VALID_PASSWORD:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")
    now = int(time.time())
    payload = {"sub": username, "iat": now, "exp": now + JWT_TTL_SECONDS}
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)
    return {"access_token": token, "token_type": "Bearer", "expires_in": JWT_TTL_SECONDS}


def require_basic(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Basic "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="basic auth required")
    try:
        decoded = base64.b64decode(authorization.removeprefix("Basic ")).decode()
        user, _, pw = decoded.partition(":")
    except Exception as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="malformed basic auth") from exc
    if user != VALID_USERNAME or pw != VALID_PASSWORD:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")
    return user


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != VALID_API_KEY:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid api key")
    return x_api_key


def require_bearer(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="bearer token required")
    token = authorization.removeprefix("Bearer ")
    try:
        decoded = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid token") from exc
    return str(decoded["sub"])
