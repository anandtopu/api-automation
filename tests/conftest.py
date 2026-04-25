"""Tests-only fixtures.

Shared fixtures (clients, auth strategies, correlation IDs, the SUT pre-flight
check) live in the *root* `conftest.py` so both `tests/` and `examples/` see
them. Anything truly tests-only lives here.

Read the root conftest.py first if you're new — it's where the heavy lifting is.
"""
