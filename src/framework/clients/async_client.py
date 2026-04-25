"""Async HTTP client — same semantics as ApiClient, built on httpx.AsyncClient.

Use this when a test needs to fire many requests concurrently (e.g. fan-out
across N entities, or load-shape sanity checks). It returns the same
`ApiResponse` wrapper so assertions don't change.
"""

from __future__ import annotations

import time
from typing import Any
from urllib.parse import urljoin

import httpx

from framework.auth import AuthStrategy, NoAuth
from framework.clients.api_client import ApiResponse
from framework.clients.exceptions import ApiHttpError, ApiTimeoutError
from framework.config import settings
from framework.utils import get_logger
from framework.utils.correlation import current_correlation_id

log = get_logger(__name__)


class AsyncApiClient:
    def __init__(
        self,
        base_url: str | None = None,
        auth: AuthStrategy | None = None,
        timeout: float | None = None,
        verify_ssl: bool | None = None,
        default_headers: dict[str, str] | None = None,
    ) -> None:
        self.base_url = (base_url or str(settings.api_base_url)).rstrip("/") + "/"
        self.auth: AuthStrategy = auth or NoAuth()
        self.timeout = timeout if timeout is not None else settings.api_timeout
        self.verify_ssl = verify_ssl if verify_ssl is not None else settings.verify_ssl
        self._default_headers = {
            "Accept": "application/json",
            "User-Agent": "api-automation-framework/0.1",
            **(default_headers or {}),
        }
        self._client = httpx.AsyncClient(timeout=self.timeout, verify=self.verify_ssl)

    async def get(self, path: str, **kw: Any) -> ApiResponse:
        return await self.request("GET", path, **kw)

    async def post(self, path: str, **kw: Any) -> ApiResponse:
        return await self.request("POST", path, **kw)

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
        expect_status: int | tuple[int, ...] | None = None,
        timeout: float | None = None,
        with_auth: bool = True,
    ) -> ApiResponse:
        url = urljoin(self.base_url, path.lstrip("/"))
        merged: dict[str, str] = {**self._default_headers, **(headers or {})}
        merged.setdefault("X-Correlation-Id", current_correlation_id())
        if with_auth:
            self.auth.apply(merged)

        start = time.perf_counter()
        try:
            raw = await self._client.request(
                method=method,
                url=url,
                params=params,
                json=json_body,
                headers=merged,
                timeout=timeout if timeout is not None else self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise ApiTimeoutError(f"{method} {url} timed out") from exc
        elapsed_ms = (time.perf_counter() - start) * 1000

        response = ApiResponse(raw, elapsed_ms, method, url)
        log.info(
            "api.async.response",
            method=method,
            url=url,
            status=response.status_code,
            elapsed_ms=round(elapsed_ms, 1),
        )

        if expect_status is not None:
            allowed = (expect_status,) if isinstance(expect_status, int) else expect_status
            if response.status_code not in allowed:
                raise ApiHttpError(
                    status_code=response.status_code,
                    method=method,
                    url=url,
                    body=_safe(response),
                )

        return response

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncApiClient:
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.aclose()


def _safe(response: ApiResponse) -> Any:
    try:
        return response.json()
    except Exception:
        return response.text[:500]
