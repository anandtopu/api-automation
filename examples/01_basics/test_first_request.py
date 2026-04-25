"""Lesson 01 — Your first request.

The bare minimum: build a client, send a GET, assert status and a body field.

Java parallel (REST Assured):
    given().baseUri("http://localhost:8000")
    .when().get("/health")
    .then().statusCode(200).body("status", equalTo("ok"));

Python equivalent below — note how the assertion phase is just plain `assert`.
"""

from __future__ import annotations

import requests


def test_health_with_raw_requests() -> None:
    """Step 1 — using `requests` directly.

    This is what every later test ultimately delegates to. Knowing this layer
    by heart is non-negotiable.
    """
    response = requests.get("http://localhost:8000/health", timeout=5)

    # `requests` returns a Response object; .status_code, .json(), .headers, .text are the basics.
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["content-type"].startswith("application/json")


def test_health_with_framework_client() -> None:
    """Step 2 — using the framework's ApiClient.

    Same test, but now we get correlation IDs, retries, allure attachments,
    and structured logging for free. This is what production tests look like.
    """
    from framework.clients import ApiClient  # noqa: PLC0415  (kept inline for the lesson)

    with ApiClient() as client:
        response = client.get("/health", expect_status=200)

    assert response.json()["status"] == "ok"
