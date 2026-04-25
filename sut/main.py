"""FastAPI System Under Test.

Run locally:
    uv run uvicorn sut.main:app --reload --port 8000

Endpoints (the framework exercises every one):

  Open / health           GET    /health
  Auth                    POST   /oauth/token            → JWT
  Basic-protected         GET    /secure/basic
  Api-key-protected       GET    /secure/api-key
  Bearer-protected        GET    /secure/bearer
  Users (CRUD)            GET    /users                  list
                          POST   /users                  create  (Bearer)
                          GET    /users/{id}             get one
                          PATCH  /users/{id}             update  (Bearer)
                          DELETE /users/{id}             delete  (Bearer)
  Nested                  GET    /users/{id}/posts       list user's posts
  Posts                   POST   /posts                  create  (Bearer)
  GraphQL                 POST   /graphql                Strawberry endpoint
  Admin (test isolation)  POST   /admin/reset            wipe + reseed
  Misbehaving (negative)  GET    /flaky                  fails 50% then succeeds
                          GET    /slow?delay_ms=...      sleeps then 200s
                          GET    /always-500             always 500s
"""

from __future__ import annotations

import asyncio
import random
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from strawberry.fastapi import GraphQLRouter

from sut.auth import (
    issue_token,
    require_api_key,
    require_basic,
    require_bearer,
)
from sut.db import store
from sut.graphql_schema import schema as gql_schema
from sut.models import (
    PostCreate,
    TokenRequest,
    UserCreate,
    UserUpdate,
)

app = FastAPI(
    title="API-Automation SUT",
    version="0.1.0",
    description="Local sandbox API for the api-automation-framework tests.",
)

app.include_router(GraphQLRouter(gql_schema), prefix="/graphql")

# Tracks per-endpoint hit counts, used by /flaky to make first-N requests fail.
_HIT_COUNTERS: dict[str, int] = {}


# ── Cross-cutting middleware ───────────────────────────────────────────────
@app.middleware("http")
async def correlation_id(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Echo the X-Correlation-Id back so the framework can verify propagation."""
    cid = request.headers.get("X-Correlation-Id", "sut-generated")
    response = await call_next(request)
    response.headers["X-Correlation-Id"] = cid
    return response


# ── Health & meta ──────────────────────────────────────────────────────────
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ── Auth ───────────────────────────────────────────────────────────────────
@app.post("/oauth/token")
def token(req: TokenRequest) -> dict[str, Any]:
    return issue_token(req.username, req.password)


@app.get("/secure/basic")
def secure_basic(user: Annotated[str, Depends(require_basic)]) -> dict[str, str]:
    return {"hello": user, "auth": "basic"}


@app.get("/secure/api-key")
def secure_api_key(_: Annotated[str, Depends(require_api_key)]) -> dict[str, str]:
    return {"hello": "anonymous", "auth": "api-key"}


@app.get("/secure/bearer")
def secure_bearer(user: Annotated[str, Depends(require_bearer)]) -> dict[str, str]:
    return {"hello": user, "auth": "bearer"}


# ── Users ──────────────────────────────────────────────────────────────────
@app.get("/users")
def list_users() -> list[dict[str, Any]]:
    return store.list_users()


@app.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    _: Annotated[str, Depends(require_bearer)],
) -> dict[str, Any]:
    return store.create_user(payload.model_dump())


@app.get("/users/{uid}")
def get_user(uid: int) -> dict[str, Any]:
    user = store.get_user(uid)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"user {uid} not found")
    return user


@app.patch("/users/{uid}")
def update_user(
    uid: int,
    payload: UserUpdate,
    _: Annotated[str, Depends(require_bearer)],
) -> dict[str, Any]:
    updated = store.update_user(uid, payload.model_dump(exclude_none=True))
    if updated is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"user {uid} not found")
    return updated


@app.delete("/users/{uid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(uid: int, _: Annotated[str, Depends(require_bearer)]) -> None:
    if not store.delete_user(uid):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"user {uid} not found")


# ── Nested ─────────────────────────────────────────────────────────────────
@app.get("/users/{uid}/posts")
def list_user_posts(uid: int) -> list[dict[str, Any]]:
    if store.get_user(uid) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"user {uid} not found")
    return store.list_posts(author_id=uid)


@app.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    _: Annotated[str, Depends(require_bearer)],
) -> dict[str, Any]:
    if store.get_user(payload.author_id) is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"author_id {payload.author_id} does not exist",
        )
    return store.create_post(payload.model_dump())


# ── Admin (test isolation) ─────────────────────────────────────────────────
@app.post("/admin/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset() -> None:
    """Tests can call this between scenarios when they need a clean slate."""
    store.reset()
    _HIT_COUNTERS.clear()


# ── Misbehaving endpoints (for negative / retry / timeout tests) ────────────
@app.get("/flaky")
def flaky(fail_first: int = 1) -> dict[str, Any]:
    """Fail the first `fail_first` requests, then succeed. Used by retry tests."""
    _HIT_COUNTERS["flaky"] = _HIT_COUNTERS.get("flaky", 0) + 1
    if _HIT_COUNTERS["flaky"] <= fail_first:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="try again")
    return {"attempt": _HIT_COUNTERS["flaky"], "ok": True}


@app.get("/slow")
async def slow(delay_ms: int = 1000) -> dict[str, Any]:
    await asyncio.sleep(delay_ms / 1000)
    return {"delay_ms": delay_ms}


@app.get("/always-500")
def always_500() -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "detail": "synthetic 500"},
    )


@app.get("/random-status")
def random_status() -> JSONResponse:
    code = random.choice([200, 400, 401, 403, 404, 500, 502, 503])
    return JSONResponse(status_code=code, content={"code": code})
