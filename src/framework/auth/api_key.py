from __future__ import annotations


class ApiKeyAuth:
    """API key auth — sets a configurable header (default `X-API-Key`)."""

    def __init__(self, api_key: str, header_name: str = "X-API-Key") -> None:
        self._api_key = api_key
        self._header_name = header_name

    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        headers[self._header_name] = self._api_key
        return headers
