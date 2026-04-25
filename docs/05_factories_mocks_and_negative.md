# Day 5 — Factories, mocks, negative testing

## Goal

By end of day:
- You generate test data with `factory_boy` instead of hardcoded dicts.
- You know which dependencies to mock and which to leave real.
- Your negative tests assert specific failure shapes, not just "non-200".

Reading time: ~30 min. Hands-on: ~90 min.

---

## 1. factory_boy + Faker — death to hardcoded data

Hardcoded test data is a smell:

```python
def test_create_user(client):
    response = client.post("/users", json={
        "name": "Test User",
        "email": "test@example.com",
        "role": "user",
    })
```

Three problems:
- Two devs writing two tests will collide on `test@example.com`.
- The test doesn't tell you which fields *matter*. Are all three required?
  Or only `name`?
- Re-running with `pytest-randomly` may flake if the API enforces unique
  emails.

With `factory_boy`:

```python
from framework.factories import UserCreateFactory

def test_create_user(client):
    payload = UserCreateFactory()                    # realistic, unique data
    response = client.post("/users", json=payload.model_dump())
```

Override only what matters:
```python
admin_payload = UserCreateFactory(role="admin")     # everything else realistic
batch = UserCreateFactory.build_batch(50)           # 50 unique users
```

**Java parallel:** EasyRandom, Instancio, or hand-rolled `*Builder` classes.

### Faker's role

Faker generates the actual values: `_faker.name()`, `_faker.email()`,
`_faker.address()`, `_faker.paragraph()`. The `unique` namespace
(`_faker.unique.email()`) prevents collisions across a single test run.

---

## 2. The mocking decision tree

For every external call, ask **"do I own this?"**

| Owner | Decision |
|-------|----------|
| The SUT itself | **Don't mock.** Hit the real SUT. The whole point of an integration test is to verify it. |
| A 3rd-party API (Stripe, Twilio, …) | **Mock.** With `responses` (sync) or `respx` (async). |
| An internal microservice you don't control in test | **Mock**, but pair with contract tests so you don't drift. |
| Time, randomness, IDs | Mock if behavior depends on them. Use `freezegun` for time. |

### responses (for `requests`)

```python
import responses

@responses.activate
def test_charges_user_via_stripe():
    responses.post(
        "https://api.stripe.com/v1/charges",
        json={"id": "ch_123", "status": "succeeded"},
        status=200,
    )
    # ... your code that calls Stripe runs against the mock
    assert len(responses.calls) == 1
```

### respx (for `httpx`)

```python
import respx
from httpx import Response

with respx.mock(base_url="https://api.stripe.com") as router:
    router.post("/v1/charges").mock(return_value=Response(200, json={"id": "ch_123"}))
    # ... your async code runs here
```

Same model, different decorator. APIs are intentionally similar.

### Anti-pattern: mocking the SUT

If you mock `GET /users/1` to return `{"id": 1, "name": "X"}` and then
assert `name == "X"`, you've tested *your mock*, not your code. The SUT
might be returning 500s; your test will still pass.

---

## 3. Writing useful negative tests

A bad negative test:
```python
def test_invalid_email_fails():
    response = client.post("/users", json={"email": "bad"})
    assert response.status_code != 200
```

Problems:
- Asserts the negation of the positive case. Will pass on `500`,
  `502`, `404` — none of which are correct outcomes.
- Doesn't pin the contract — if the API starts returning `200 + error in body`,
  this test still passes.

Good negative test:
```python
def test_invalid_email_returns_422_with_message():
    response = client.post("/users", json={"name": "x", "email": "bad"})
    assert_status(response, 422)
    assert_that(str(response.json())).contains("email")
```

Now you've pinned:
- Status code (`422`, not "not 2xx")
- Failure shape (an error mentioning the offending field)

Use `@pytest.mark.parametrize` with descriptive `id=...` to enumerate
boundary cases — see `tests/api/test_auth.py::test_secure_endpoints_reject_bad_credentials`
for the pattern.

---

## 4. Boundary, equivalence, and combinatorial coverage

Two cheap heuristics that pay off:

**Equivalence partitioning** — group inputs into "behaves the same" buckets.
For an int field with min=1, max=100:
- Below valid (`0`, `-1`)
- Within valid (`1`, `50`, `100`)
- Above valid (`101`, `999999`)
- Wrong type (`"50"`, `null`)

**Boundary value analysis** — test the edges (1, 100) plus one beyond (0, 101).

Drive both with `parametrize`:

```python
@pytest.mark.parametrize(
    ("value", "expected_status"),
    [
        pytest.param(0, 422, id="below-min"),
        pytest.param(1, 200, id="min-edge"),
        pytest.param(100, 200, id="max-edge"),
        pytest.param(101, 422, id="above-max"),
        pytest.param("50", 422, id="wrong-type"),
    ],
)
def test_quantity_boundaries(client, value, expected_status):
    ...
```

---

## 5. Test isolation — when do you need it?

Not always. Two strategies:

**Order-independent tests** — preferred. Each test creates the data it
needs and tears it down (see the `created_user` fixture). Tests can run in
any order, in parallel, on a shared DB.

**Reset-based isolation** — fall back when shared state is unavoidable. Use
the `clean_state` fixture (calls `/admin/reset` before & after). Cost: tests
serialize on the reset endpoint, can't run in parallel against the same SUT.

**Pick order-independent first.** Reset is the escape hatch.

---

## 6. Hands-on exercises

1. Add a `PasswordFactory` that generates passwords meeting a complexity
   policy (≥8 chars, mixed case, digit). Use it in a parametrized test that
   exercises both valid and invalid passwords.
2. Pick one external API your team uses and write a `responses`-based test
   that simulates: success, 429 rate-limited, 500 server error, network
   timeout. Verify your code handles each.
3. Find a negative test in `tests/` that asserts only `status != 200` and
   tighten it.

---

## 7. End-of-day checklist

- [ ] You replaced at least one hardcoded dict with a factory.
- [ ] You can articulate when to mock and when not to.
- [ ] Your negative tests assert specific status codes + body shape.
- [ ] You ran `pytest examples/06_mocks/ -v`.

**Tomorrow:** async, GraphQL, Pact, and Locust — the breadth chapters.
