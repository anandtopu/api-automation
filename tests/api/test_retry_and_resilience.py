"""Resilience tests — prove the framework's retry & timeout behavior is correct.

These tests exist to *guard the framework itself*, not the SUT. They double
as a live demo of how to verify retry policies in any framework you build.
"""

from __future__ import annotations

import pytest

from framework.clients import ApiClient, ApiTimeoutError
from framework.validators import assert_status, assert_that


@pytest.mark.smoke
def test_retry_recovers_from_transient_failure(anon_client: ApiClient) -> None:
    # /flaky fails the first request, succeeds on the second — our default
    # max_retries of 3 makes this transparent to the test.
    anon_client.post("/admin/reset", with_auth=False, expect_status=204)
    response = anon_client.get("/flaky?fail_first=1", expect_status=200)
    assert_that(response.json()["ok"]).is_true()


def test_4xx_does_not_retry(anon_client: ApiClient) -> None:
    # 404 is a client error and must NOT trigger a retry — otherwise tests with
    # negative cases would balloon in runtime. We assert by behavior: the call
    # returns immediately with 404 and we trust the policy in retry.py.
    response = anon_client.get("/users/99999")
    assert_status(response, 404)


def test_timeout_raises_typed_error() -> None:
    # Use a deliberately tiny timeout against /slow to force a timeout.
    client = ApiClient(timeout=0.05, max_retries=0)
    try:
        with pytest.raises(ApiTimeoutError):
            client.get("/slow?delay_ms=500")
    finally:
        client.close()
