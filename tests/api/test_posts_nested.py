"""Nested-resource tests — `/users/{id}/posts` and cross-entity validation."""

from __future__ import annotations

import pytest

from framework.clients import ApiClient
from framework.factories import PostCreateFactory
from framework.models import User
from framework.validators import assert_status, assert_that

pytestmark = pytest.mark.regression


def test_create_post_for_user(auth_client: ApiClient, created_user: User) -> None:
    payload = PostCreateFactory(author_id=created_user.id)
    created = auth_client.post("/posts", json_body=payload.model_dump(), expect_status=201).json()

    listed = auth_client.get(f"/users/{created_user.id}/posts", expect_status=200).json()
    assert_that([p["id"] for p in listed]).contains(created["id"])


@pytest.mark.negative
def test_create_post_for_unknown_author_fails(auth_client: ApiClient) -> None:
    payload = PostCreateFactory(author_id=99999)
    response = auth_client.post("/posts", json_body=payload.model_dump())
    assert_status(response, 422)
    assert_that(str(response.json())).contains("does not exist")
