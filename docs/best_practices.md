# Best Practices

Patterns this framework follows, and why. When in doubt, do as the framework
does.

---

## Test design

### 1. One concept per test

A test should fail for one reason. If three assertions could each be the
cause, split into three tests. Easier to triage, easier to name.

```python
# ✗ multi-purpose
def test_create_user(client):
    r = client.post("/users", json=...)
    assert r.status_code == 201
    assert r.json()["id"] > 0
    assert r.headers["Location"].startswith("/users/")
    follow_up = client.get(r.headers["Location"])
    assert follow_up.status_code == 200
    assert follow_up.json()["email"] == ...

# ✓ split
def test_create_user_returns_201_with_id(client): ...
def test_create_user_sets_location_header(client): ...
def test_created_user_is_fetchable(client): ...
```

### 2. Arrange / Act / Assert — visible

Whitespace separates the three phases. A reader scans top-to-bottom and
sees the structure without reading code. Use `with api_step("...")` blocks
for explicit Allure-rendered phases when the test has multiple HTTP calls.

### 3. Tests must be order-independent

`pytest-randomly` is enabled. If your test fails when run in a different
order, it's broken — fix the test, don't pin the order. The right answer
is almost always "create the data the test needs, clean it up on teardown".

### 4. No conditional logic in tests

`if`/`else`/`for` in test bodies is a smell. The test is now describing
behavior that depends on runtime state. Use `parametrize` for the
"different cases" need; use a fixture for "different setup" needs.

### 5. Name tests like sentences

`test_<subject>_<expected_behavior>` reads as a fact in the report.

```
test_get_user_by_id_returns_typed_model
test_create_user_rejects_invalid_payload
test_secure_endpoints_reject_bad_credentials
```

Don't use opaque IDs (`test_001`) or implementation-leaky names
(`test_post_users_endpoint_2`).

---

## HTTP

### 6. Always use `expect_status` for happy paths

```python
client.get("/users/1", expect_status=200)
```

vs.

```python
r = client.get("/users/1")
assert r.status_code == 200
```

The first form lets the framework include the response body in the
exception message — saving you a debugging round trip.

### 7. Don't retry 4xx responses

The retry policy in `framework/clients/retry.py` only retries on transient
failures (5xx, network errors). 4xx means *the request was wrong* — retrying
hides bugs and slows the suite. Resist requests to "just retry everything".

### 8. Use the typed exception hierarchy

`ApiHttpError`, `ApiTimeoutError`, `ApiClientError` are the only exceptions
the framework raises. Catch them in tests; don't catch raw `requests.HTTPError`
because it leaks the underlying library and makes async-port harder.

### 9. Set per-request timeouts when defaults aren't right

Long-poll endpoints, large uploads, slow integrations — pass `timeout=` per
call rather than mutating the global setting.

---

## Data

### 10. Use factories, not inline dicts

Hardcoded dicts collide, drift, and don't communicate intent.

```python
# ✗
client.post("/users", json={"name": "X", "email": "x@y.z", "role": "user"})

# ✓
client.post("/users", json=UserCreateFactory().model_dump())

# ✓ when one field matters
client.post("/users", json=UserCreateFactory(role="admin").model_dump())
```

### 11. Pin only the fields the test cares about

A test for "admin role is honored" should override `role`, leave the rest
as factory defaults. The reader can then see what the test is *really*
about.

### 12. Validate response structure with Pydantic OR JSON Schema

Don't assert on `dict[str, Any]` ergonomically — you'll write
`response["nested"]["fild"]` and won't catch the typo.

```python
user = User.model_validate(response.json())   # ← typed, IDE-aware
assert user.email                              # ← autocomplete works
```

---

## Fixtures

### 13. Pick the narrowest scope that works

`function` (default) is correct unless the setup is expensive AND the
fixture is immutable. Most fixtures should be function-scoped.

`session` scope is for things like `bearer_token` — minted once, immutable
for the run. Use it sparingly.

### 14. Always teardown, even on failure

Use the `yield` pattern in fixtures. The teardown code after `yield` runs
even when the test raises. Functionally equivalent to a `finally` block.

```python
@pytest.fixture
def created_user(client):
    user = client.post("/users", ...).json()
    yield user
    client.delete(f"/users/{user['id']}", expect_status=(204, 404))   # tolerate already-deleted
```

### 15. Compose fixtures, don't inherit base classes

If `auth_client` needs `bearer_auth`, request it. Don't shoehorn shared
setup into a `BaseTest` superclass — that's the TestNG mindset.

### 16. autouse for *cross-cutting* concerns only

Correlation IDs, log capture, time-freeze — yes. Test data, clients,
config — never. Visible parameters > magical injection.

---

## Configuration

### 17. Never hardcode environment URLs in tests

Always go through `settings.api_base_url`. Tests must run against any
environment without code changes.

### 18. Secrets via env vars; never committed

`.env` is gitignored; `.env.example` shows the schema. CI gets secrets from
the platform's secret store.

### 19. Use `SecretStr` for sensitive fields

Pydantic's `SecretStr` masks values in `repr()` so they never accidentally
land in logs. Call `.get_secret_value()` only at the moment of use.

---

## Reporting

### 20. Group multi-call tests with `api_step`

Allure renders `with api_step("...")` blocks as collapsible sections. A
reader of the report can see what your test *did* without reading the
source.

### 21. Always include a correlation ID in failure messages

The framework already attaches it to every request. When debugging a CI
failure: open the Allure attachment → grab the correlation ID → grep
server logs for the same ID.

### 22. Don't post-process Allure results in tests

Tests should produce results; the report tool consumes them. Mixing the two
makes tests slow and brittle.

---

## CI

### 23. Smoke on every PR; full regression nightly

Fast feedback for developers, full coverage daily. We mark accordingly:
`@pytest.mark.smoke` and `@pytest.mark.regression`.

### 24. `--reruns 1` is the cap

Higher reruns hide flakes. Treat any retry-saved test as a bug to triage,
not as a victory.

### 25. Cancel in-flight runs on rapid pushes

`concurrency: cancel-in-progress: true` in GH Actions. Same-branch pushes
overlap; the older run is wasted CI time.

### 26. Always upload artifacts on failure

`if: always()` for artifact-upload steps. The most useful runs to debug
are the failed ones, and they're the ones where steps tend to skip if
you're not careful.

---

## Code style

### 27. Use the framework's `assert_that`, not raw `assertpy`

```python
from framework.validators import assert_that
```

This is the import path tests should use — it's a re-export, but it lets
us swap the underlying lib later without touching tests.

### 28. Type hints in framework code; optional in tests

The `[tool.mypy]` config in `pyproject.toml` enforces strict typing on
`src/framework` and ignores tests. This matches reality: framework is
shared infrastructure (deserves the rigor); tests are throwaway (don't
need it). Type hints in tests are nice; not required.

### 29. F-strings over `.format()` over `%`

```python
f"user {uid}"        # ✓
"user {}".format(uid)   # ✗ (legacy)
"user %s" % uid         # ✗ (legacy)
```

### 30. Prefer `pathlib` over string-concat for paths

```python
from pathlib import Path
schema = Path(__file__).parent / "schemas" / "user.json"
```
