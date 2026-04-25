from __future__ import annotations


class BearerAuth:
    """Bearer token — `Authorization: Bearer <token>`.

    The token is *passed in*, not fetched. Use `OAuth2Auth` if you need the
    framework to mint and refresh the token automatically.
    """

    def __init__(self, token: str) -> None:
        if not token:
            raise ValueError("BearerAuth requires a non-empty token")
        self._token = token

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        headers["Authorization"] = f"Bearer {self._token}"
        return headers
