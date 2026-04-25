from __future__ import annotations

import factory
from faker import Faker

from framework.models import PostCreate

_faker = Faker()


class PostCreateFactory(factory.Factory):  # type: ignore[misc]
    class Meta:
        model = PostCreate

    author_id = 1
    title = factory.LazyFunction(lambda: _faker.sentence(nb_words=6).rstrip("."))
    body = factory.LazyFunction(lambda: _faker.paragraph(nb_sentences=3))
