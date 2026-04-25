"""Synchronous HTTP client — the workhorse for 90% of tests.

Built on `requests`. Wraps:
  * pluggable auth strategies
  * configurable retries (only on transient failures)
  * a unified `ApiResponse` so tests can switch between sync/async clients
    and even between requests/httpx without rewriting assertions
  * automatic correlation-id propagation
  * Allure attachment of every request and response
"""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urljoin

import allure
import requests
from requests import Response, Session

from framework.auth import AuthStrategy, NoAuth
from framework.clients.exceptions import ApiHttpError, ApiTimeoutError
from framework.clients.retry import with_retries
from framework.config import settings
from framework.utils import get_logger
from framework.utils.correlation import current_correlation_id

log = get_logger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})


class ApiResponse:
    """Library-agnostic response wrapper.

    Wraps either `requests.Response` or `httpx.Response`. Tests assert against
    `.status_code`, `.json()`, `.headers`, `.elapsed_ms` — never against the
    underlying library type. This is what lets us swap clients in fixtures.
    """

    __slots__ = ("_raw", "elapsed_ms", "request_method", "request_url")

    def __init__(self, raw: Any, elapsed_ms: float, method: str, url: str) -> None:
        self._raw = raw
        self.elapsed_ms = elapsed_ms
        self.request_method = method
        self.request_url = url

    @property
    def status_code(self) -> int:
        return int(self._raw.status_code)

    @property
    def headers(self) -> dict[str, str]:
        # Wrap in a case-insensitive dict — requests/httpx behave that way natively,
        # but `dict(...)` would otherwise lose the case-insensitivity tests rely on.
        from requests.structures import CaseInsensitiveDict  # noqa: PLC0415

        return CaseInsensitiveDict(dict(self._raw.headers))  # type: ignore[return-value]

    @property
    def text(self) -> str:
        return str(self._raw.text)

    @property
    def content(self) -> bytes:
        return bytes(self._raw.content)

    def json(self) -> Any:
        return self._raw.json()

    def __repr__(self) -> str:
        return (
            f"<ApiResponse {self.request_method} {self.request_url} "
            f"→ {self.status_code} in {self.elapsed_ms:.1f}ms>"
        )


class ApiClient:
    """Thin, opinionated wrapper around `requests.Session`.

    Designed so tests can stay declarative:
        client.get("/users/1").json()
        client.post("/users", json={...}, expect_status=201)
    """

    def __init__(
        self,
        base_url: str | None = None,
        auth: AuthStrategy | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        retry_backoff: float | None = None,
        verify_ssl: bool | None = None,
        default_headers: dict[str, str] | None = None,
    ) -> None:
        self.base_url = (base_url or str(settings.api_base_url)).rstrip("/") + "/"
        self.auth: AuthStrategy = auth or NoAuth()
        self.timeout = timeout if timeout is not None else settings.api_timeout
        self.verify_ssl = verify_ssl if verify_ssl is not None else settings.verify_ssl
        self._session: Session = requests.Session()
        self._default_headers = {
            "Accept": "application/json",
            "User-Agent": "api-automation-framework/0.1",
            **(default_headers or {}),
        }

        # Wrap _send with the retry decorator, configurable per-instance.
        self._send_with_retry = with_retries(
            max_attempts=(max_retries if max_retries is not None else settings.max_retries) + 1,
            backoff_seconds=(
                retry_backoff if retry_backoff is not None else settings.retry_backoff_seconds
            ),
        )(self._send_once)

    # ── Verb helpers ──
    def get(self, path: str, **kw: Any) -> ApiResponse:
        return self.request("GET", path, **kw)

    def post(self, path: str, **kw: Any) -> ApiResponse:
        return self.request("POST", path, **kw)

    def put(self, path: str, **kw: Any) -> ApiResponse:
        return self.request("PUT", path, **kw)

    def patch(self, path: str, **kw: Any) -> ApiResponse:
        return self.request("PATCH", path, **kw)

    def delete(self, path: str, **kw: Any) -> ApiResponse:
        return self.request("DELETE", path, **kw)

    # ── Core ──
    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        data: Any = None,
        files: Any = None,
        headers: dict[str, str] | None = None,
        expect_status: int | tuple[int, ...] | None = None,
        timeout: float | None = None,
        with_auth: bool = True,
    ) -> ApiResponse:
        """Single entrypoint — verb helpers all funnel through this method.

        `expect_status` lets you both assert and let raise-on-other-status happen
        in the framework rather than in every test.
        """
        url = urljoin(self.base_url, path.lstrip("/"))
        merged: dict[str, str] = {**self._default_headers, **(headers or {})}
        merged.setdefault("X-Correlation-Id", current_correlation_id())
        if with_auth:
            self.auth.apply(merged)

        log.info("api.request", method=method, url=url)
        try:
            response = self._send_with_retry(
                method=method,
                url=url,
                params=params,
                json_body=json_body,
                data=data,
                files=files,
                headers=merged,
                timeout=timeout if timeout is not None else self.timeout,
            )
        except requests.HTTPError as exc:
            # Retries exhausted on a 5xx — return the last response so the caller
            # can assert / handle it just like any other response.
            if exc.response is None:
                raise
            response = ApiResponse(
                exc.response,
                getattr(exc, "elapsed_ms", 0.0),
                method,
                url,
            )

        if expect_status is not None:
            allowed = (expect_status,) if isinstance(expect_status, int) else expect_status
            if response.status_code not in allowed:
                raise ApiHttpError(
                    status_code=response.status_code,
                    method=method,
                    url=url,
                    body=_safe_body(response),
                    message=(
                        f"expected one of {allowed}, got {response.status_code}: "
                        f"{_safe_body(response)!r}"
                    ),
                )

        return response

    # ── Internals ──
    def _send_once(
        self,
        *,
        method: str,
        url: str,
        params: dict[str, Any] | None,
        json_body: Any,
        data: Any,
        files: Any,
        headers: dict[str, str],
        timeout: float,
    ) -> ApiResponse:
        start = time.perf_counter()
        try:
            raw = self._session.request(
                method=method,
                url=url,
                params=params,
                json=json_body,
                data=data,
                files=files,
                headers=headers,
                timeout=timeout,
                verify=self.verify_ssl,
            )
        except requests.Timeout as exc:
            raise ApiTimeoutError(f"{method} {url} timed out after {timeout}s") from exc

        elapsed_ms = (time.perf_counter() - start) * 1000
        log.info(
            "api.response",
            method=method,
            url=url,
            status=raw.status_code,
            elapsed_ms=round(elapsed_ms, 1),
        )
        _attach_to_allure(method, url, headers, json_body or data, raw, elapsed_ms)

        # Trigger a retry on transient server errors. tenacity catches the HTTPError,
        # waits, and re-invokes us. The exception carries the response so the
        # request() wrapper can return it once retries are exhausted.
        if raw.status_code in _RETRYABLE_STATUS_CODES:
            err = requests.HTTPError(f"retryable status {raw.status_code}", response=raw)
            err.elapsed_ms = elapsed_ms  # type: ignore[attr-defined]
            err.method = method  # type: ignore[attr-defined]
            err.url = url  # type: ignore[attr-defined]
            raise err

        return ApiResponse(raw, elapsed_ms, method, url)

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> ApiClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


# ── Allure helpers ──
def _safe_body(response: ApiResponse) -> Any:
    try:
        return response.json()
    except (json.JSONDecodeError, ValueError):
        return response.text[:500]


def _attach_to_allure(
    method: str,
    url: str,
    headers: dict[str, str],
    body: Any,
    raw: Response,
    elapsed_ms: float,
) -> None:
    """Best-effort Allure attachment — never fail the test if reporting is off."""
    try:
        redacted = {
            k: ("<redacted>" if k.lower() in {"authorization", "x-api-key", "cookie"} else v)
            for k, v in headers.items()
        }
        request_dump = {
            "method": method,
            "url": url,
            "headers": redacted,
            "body": body,
        }
        response_dump = {
            "status": raw.status_code,
            "elapsed_ms": round(elapsed_ms, 1),
            "headers": dict(raw.headers),
            "body": _safe_body(ApiResponse(raw, elapsed_ms, method, url)),
        }
        allure.attach(
            json.dumps(request_dump, indent=2, default=str),
            name=f"REQUEST {method} {url}",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            json.dumps(response_dump, indent=2, default=str),
            name=f"RESPONSE {raw.status_code}",
            attachment_type=allure.attachment_type.JSON,
        )
    except Exception:
        log.debug("allure attachment skipped", exc_info=True)
