"""Lesson 03 — Data-driven testing with @pytest.mark.parametrize.

The Python equivalent of TestNG's @DataProvider or JUnit 5's
@ParameterizedTest, but with much less ceremony.
"""

from __future__ import annotations

import pytest

from framework.clients import ApiClient


# ── 1. The basic form — one parameter, three values ──
@pytest.mark.parametrize("user_id", [1, 2])
def test_seeded_users_are_fetchable(anon_client: ApiClient, user_id: int) -> None:
    response = anon_client.get(f"/users/{user_id}")
    assert response.status_code == 200


# ── 2. Multiple parameters, custom ids ──
@pytest.mark.parametrize(
    ("user_id", "expected_status"),
    [
        pytest.param(1, 200, id="seeded-user"),
        pytest.param(2, 200, id="other-seeded-user"),
        pytest.param(99999, 404, id="missing-user"),
        pytest.param(-1, 404, id="negative-id"),  # FastAPI's path parser still routes this
    ],
)
def test_get_user_status_codes(anon_client: ApiClient, user_id: int, expected_status: int) -> None:
    response = anon_client.get(f"/users/{user_id}")
    assert response.status_code == expected_status


# ── 3. Stacked parametrize — produces the cross-product ──
@pytest.mark.parametrize("user_id", [1, 2])
@pytest.mark.parametrize("path_template", ["/users/{}", "/users/{}/posts"])
def test_endpoints_all_return_200_for_seeded_users(
    anon_client: ApiClient, user_id: int, path_template: str
) -> None:
    """4 tests generated: (1, /users/1), (1, /users/1/posts), (2, /users/2), (2, /users/2/posts)."""
    response = anon_client.get(path_template.format(user_id))
    assert response.status_code == 200


# ── 4. Loading data from an external source ──
def _load_user_cases() -> list[tuple[int, int]]:
    # In real life this might come from a CSV/JSON; we keep it inline here.
    return [(1, 200), (99999, 404)]


@pytest.mark.parametrize(("user_id", "expected"), _load_user_cases())
def test_user_cases_from_loader(anon_client: ApiClient, user_id: int, expected: int) -> None:
    assert anon_client.get(f"/users/{user_id}").status_code == expected
