"""REST-API-specific fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from framework.clients import ApiClient
from framework.factories import UserCreateFactory
from framework.models import User


@pytest.fixture
def created_user(auth_client: ApiClient) -> Iterator[User]:
    """Create a user, yield it as a typed model, delete on teardown.

    Pattern: arrange in `before yield`, cleanup in `after yield`.
    Even if a test raises, the cleanup still runs (because of try/finally
    semantics built into generator fixtures).
    """
    payload = UserCreateFactory()
    response = auth_client.post("/users", json_body=payload.model_dump(), expect_status=201)
    user = User.model_validate(response.json())
    try:
        yield user
    finally:
        auth_client.delete(f"/users/{user.id}", expect_status=(204, 404))
