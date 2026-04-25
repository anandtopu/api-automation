"""Test data factories.

`factory_boy` + `Faker` is the Python equivalent of Java's `FixtureFactory` /
`Instancio` / `EasyRandom`. Tests get realistic data without coupling to it.
"""

from framework.factories.post_factory import PostCreateFactory
from framework.factories.user_factory import UserCreateFactory

__all__ = ["PostCreateFactory", "UserCreateFactory"]
