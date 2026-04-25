"""Tiny GraphQL schema (Strawberry) so the framework has something to test.

Exposes the same User data the REST endpoints expose, but via GraphQL —
useful for the GraphQL chapter of the docs.
"""

from __future__ import annotations

import strawberry

from sut.db import store


@strawberry.type
class User:
    id: int
    name: str
    email: str
    role: str


@strawberry.type
class Query:
    @strawberry.field
    def users(self) -> list[User]:
        return [User(**u) for u in store.list_users()]

    @strawberry.field
    def user(self, id: int) -> User | None:
        u = store.get_user(id)
        return User(**u) if u else None


@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_user(self, name: str, email: str, role: str = "user") -> User:
        u = store.create_user({"name": name, "email": email, "role": role})
        return User(**u)


schema = strawberry.Schema(query=Query, mutation=Mutation)
