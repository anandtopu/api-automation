"""Full CRUD coverage for /users — happy path, schema validation, negative cases.

Notice the patterns:
  * Pydantic models for type-safe responses (no dict[str, Any] in test code).
  * factory_boy for generating valid payloads (no hardcoded fixtures).
  * JSON Schema validation for catching contract drift.
  * `created_user` fixture handles its own teardown — no explicit cleanup in tests.
"""

from __future__ import annotations

import pytest

from framework.clients import ApiClient
from framework.factories import UserCreateFactory
from framework.models import User
from framework.reporting import api_step, feature, story
from framework.validators import (
    assert_response_ok,
    assert_status,
    assert_that,
    validate_response_schema,
)

pytestmark = [pytest.mark.regression, feature("Users")]


@story("List users")
@pytest.mark.smoke
def test_list_users_returns_seeded_data(anon_client: ApiClient) -> None:
    response = anon_client.get("/users")
    assert_response_ok(response)
    users = [User.model_validate(item) for item in response.json()]
    assert_that(users).is_not_empty()
    assert_that([u.email for u in users]).contains("alice@example.com")


@story("Get one user")
def test_get_user_by_id_returns_typed_model(anon_client: ApiClient) -> None:
    response = anon_client.get("/users/1", expect_status=200)
    user = User.model_validate(response.json())
    assert_that(user.id).is_equal_to(1)
    assert_that(user.email).matches(r".+@.+\..+")


@story("Get one user")
def test_get_user_response_matches_json_schema(anon_client: ApiClient) -> None:
    response = anon_client.get("/users/1", expect_status=200)
    validate_response_schema(response, "user.json")


@story("Get one user")
@pytest.mark.negative
def test_get_unknown_user_returns_404(anon_client: ApiClient) -> None:
    response = anon_client.get("/users/99999")
    assert_status(response, 404)
    assert_that(response.json()["detail"]).contains("not found")


@story("Create user")
def test_create_user_round_trip(auth_client: ApiClient) -> None:
    with api_step("build a realistic payload via factory"):
        payload = UserCreateFactory()

    with api_step("POST /users"):
        created = auth_client.post(
            "/users", json_body=payload.model_dump(), expect_status=201
        ).json()
        new_id = created["id"]

    try:
        with api_step("GET /users/{id} confirms persistence"):
            fetched = auth_client.get(f"/users/{new_id}", expect_status=200).json()
            # contains_entry takes one k/v at a time; chain for multi-field check.
            assert_that(fetched).contains_entry({"name": payload.name})
            assert_that(fetched).contains_entry({"email": payload.email})
    finally:
        auth_client.delete(f"/users/{new_id}", expect_status=204)


@story("Create user")
@pytest.mark.negative
@pytest.mark.parametrize(
    ("payload", "expected_keyword"),
    [
        ({"email": "a@b.c"}, "name"),
        ({"name": "x"}, "email"),
        ({"name": "x", "email": "not-an-email"}, "email"),
        ({"name": "", "email": "a@b.c"}, "name"),
    ],
)
def test_create_user_rejects_invalid_payload(
    auth_client: ApiClient, payload: dict, expected_keyword: str
) -> None:
    response = auth_client.post("/users", json_body=payload)
    assert_status(response, 422)
    body = str(response.json())
    assert_that(body).contains(expected_keyword)


@story("Update user")
def test_patch_user_partial_update(auth_client: ApiClient, created_user: User) -> None:
    response = auth_client.patch(
        f"/users/{created_user.id}",
        json_body={"role": "admin"},
        expect_status=200,
    )
    assert_that(response.json()["role"]).is_equal_to("admin")
    assert_that(response.json()["name"]).is_equal_to(created_user.name)  # untouched


@story("Delete user")
def test_delete_user_then_404_on_get(auth_client: ApiClient, created_user: User) -> None:
    auth_client.delete(f"/users/{created_user.id}", expect_status=204)
    follow_up = auth_client.get(f"/users/{created_user.id}")
    assert_status(follow_up, 404)
