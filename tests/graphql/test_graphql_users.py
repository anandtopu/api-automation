"""GraphQL coverage — query, mutation, and error handling."""

from __future__ import annotations

import pytest

from framework.clients import GraphQLClient
from framework.validators import assert_that

pytestmark = pytest.mark.graphql


def test_query_users(graphql_client: GraphQLClient) -> None:
    result = graphql_client.execute(
        """
        query AllUsers {
            users { id name email role }
        }
        """,
        operation_name="AllUsers",
    )
    users = result["data"]["users"]
    assert_that(users).is_not_empty()
    assert_that(users[0]).contains_key("id", "name", "email", "role")


def test_mutation_create_user(graphql_client: GraphQLClient) -> None:
    result = graphql_client.execute(
        """
        mutation NewUser($name: String!, $email: String!, $role: String!) {
            createUser(name: $name, email: $email, role: $role) {
                id name email role
            }
        }
        """,
        variables={"name": "Carol", "email": "carol@example.com", "role": "user"},
    )
    created = result["data"]["createUser"]
    assert_that(created["name"]).is_equal_to("Carol")
    assert_that(created["id"]).is_greater_than(0)


def test_query_with_variables(graphql_client: GraphQLClient) -> None:
    result = graphql_client.execute(
        """
        query OneUser($id: Int!) {
            user(id: $id) { id name }
        }
        """,
        variables={"id": 1},
    )
    assert_that(result["data"]["user"]["id"]).is_equal_to(1)
