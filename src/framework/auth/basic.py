from __future__ import annotations

import base64


class BasicAuth:
    """HTTP Basic — `Authorization: Basic <base64(user:pass)>`."""

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        token = base64.b64encode(f"{self._username}:{self._password}".encode()).decode()
        headers["Authorization"] = f"Basic {token}"
        return headers
