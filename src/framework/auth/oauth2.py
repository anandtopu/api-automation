"""OAuth2 client-credentials grant — token cached until ~30s before expiry."""

from __future__ import annotations

import time
from threading import Lock
from typing import Any

import requests


class OAuth2Auth:
    def __init__(
        self,
        token_url: str,
        client_id: str,
        client_secret: str,
        scope: str | None = None,
        username: str | None = None,
        password: str | None = None,
        leeway_seconds: int = 30,
        timeout: float = 10.0,
    ) -> None:
        self._token_url = token_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._scope = scope
        self._username = username
        self._password = password
        self._leeway = leeway_seconds
        self._timeout = timeout
        self._lock = Lock()
        self._token: str | None = None
        self._expires_at: float = 0.0

    def _fetch(self) -> dict[str, Any]:
        # Default to client_credentials, but allow password-grant if creds provided
        # (the SUT in this repo expects username/password — real APIs typically use client_credentials).
        if self._username is not None and self._password is not None:
            payload = {"username": self._username, "password": self._password}
            response = requests.post(self._token_url, json=payload, timeout=self._timeout)
        else:
            payload = {
                "grant_type": "client_credentials",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            }
            if self._scope:
                payload["scope"] = self._scope
            response = requests.post(self._token_url, data=payload, timeout=self._timeout)
        response.raise_for_status()
        body: dict[str, Any] = response.json()
        return body

    def _refresh_if_needed(self) -> str:
        with self._lock:
            now = time.time()
            if self._token is None or now >= self._expires_at - self._leeway:
                data = self._fetch()
                self._token = data["access_token"]
                self._expires_at = now + int(data.get("expires_in", 3600))
            assert self._token is not None  # narrow for mypy
            return self._token

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        headers["Authorization"] = f"Bearer {self._refresh_if_needed()}"
        return headers

    def invalidate(self) -> None:
        """Force the next call to fetch a fresh token. Useful for negative tests."""
        with self._lock:
            self._token = None
            self._expires_at = 0.0
