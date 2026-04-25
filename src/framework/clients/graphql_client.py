"""Tiny GraphQL client — wraps requests so we share auth + retry + logging.

Most tests want one-shot queries; this client gives them a clean API without
pulling in `gql`'s heavier client object model. We expose `gql` for the rare
test that needs schema introspection or subscriptions.
"""

from __future__ import annotations

from typing import Any

from framework.auth import AuthStrategy
from framework.clients.api_client import ApiClient
from framework.clients.exceptions import ApiClientError


class GraphQLClient:
    def __init__(
        self,
        base_url: str | None = None,
        endpoint: str = "/graphql",
        auth: AuthStrategy | None = None,
        timeout: float | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._http = ApiClient(base_url=base_url, auth=auth, timeout=timeout)

    def execute(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
        operation_name: str | None = None,
        raise_on_errors: bool = True,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"query": query}
        if variables is not None:
            payload["variables"] = variables
        if operation_name is not None:
            payload["operationName"] = operation_name
        response = self._http.post(self._endpoint, json_body=payload, expect_status=200)
        body = response.json()
        if raise_on_errors and "errors" in body and body["errors"]:
            raise ApiClientError(f"GraphQL errors: {body['errors']!r}")
        return body  # type: ignore[no-any-return]

    def close(self) -> None:
        self._http.close()
