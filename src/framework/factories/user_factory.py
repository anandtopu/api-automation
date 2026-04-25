from __future__ import annotations

import factory
from faker import Faker

from framework.models import UserCreate

_faker = Faker()


class UserCreateFactory(factory.Factory):  # type: ignore[misc]
    """Build realistic UserCreate payloads.

    Usage:
        UserCreateFactory()                       # default user
        UserCreateFactory(role="admin")           # override one field
        UserCreateFactory.build_batch(5)          # list of 5
        UserCreateFactory.stub(email="x@y.z")     # dict (skip the model)
    """

    class Meta:
        model = UserCreate

    name = factory.LazyFunction(_faker.name)
    email = factory.LazyFunction(_faker.unique.email)
    role = "user"
