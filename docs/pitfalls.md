# Common Pitfalls

The mistakes Java devs make in their first month with Python test
automation. Avoid these and you'll skip the painful months of
"why-doesn't-this-work?".

---

## 1. Mutable default arguments

```python
def add_user(payload, headers=[]):       # ✗ DANGER
    headers.append(("X-Test", "yes"))
    ...
```

The default `[]` is created **once** at function-definition time and shared
across every call. Repeated calls accumulate.

**Fix:**
```python
def add_user(payload, headers=None):     # ✓
    headers = headers or []
    headers.append(("X-Test", "yes"))
```

This bites Java devs because Java has no analogue — every call gets fresh
default arguments. Python doesn't.

---

## 2. `==` vs `is`

`==` calls `__eq__`. `is` checks object identity (same memory address).

```python
a = [1, 2]
b = [1, 2]
a == b   # True
a is b   # False
```

Use `is` only for: `is None`, `is True`, `is False`, sentinel singletons.
For everything else, `==`.

Java's `==` (for objects) is `is`; `.equals()` is `==`. Reverse the
intuition.

---

## 3. Class fixtures vs instance fixtures

```python
class MyTest:
    counter = 0    # ← CLASS attribute, shared across all tests in class

    def test_a(self):
        self.counter += 1   # actually creates an instance attribute
        ...
```

If you reach for class-level state, use a module-level constant instead, or
better, a fixture. State on test classes is almost always a bug.

---

## 4. `requests` doesn't time out by default

```python
requests.get(url)   # ✗ no timeout — can hang forever
requests.get(url, timeout=10)   # ✓
```

Our `ApiClient` always passes a timeout (defaults to `settings.api_timeout`).
If you call `requests` directly, set one yourself.

---

## 5. JSON parsing assumes the body is JSON

```python
data = response.json()    # raises JSONDecodeError if body is text/HTML
```

Always check status first or use `expect_status=` to fail fast with a useful
message. Our framework's exception messages already include the body.

---

## 6. `print()` in tests instead of `log`

`print` calls go to stdout, which pytest captures by default — confusing
output. Use the logger:

```python
log = get_logger(__name__)
log.info("debug.event", user_id=user.id)
```

The logger output respects the `LOG_LEVEL` setting and is structured.

---

## 7. Silent dict access

```python
user_id = response.json().get("id")    # silently None on missing key
do_something(user_id + 1)              # TypeError much later
```

Either:
- Use Pydantic models — missing fields raise immediately.
- Use direct indexing (`response.json()["id"]`) — KeyError immediately.

Avoid `.get(...)` unless missing-is-allowed is the actual semantic.

---

## 8. Forgetting to close `requests.Session` (or `httpx.AsyncClient`)

Sessions hold a connection pool. Leaking them across many tests is a
slow drift toward exhaustion.

**Fix:** use the framework's clients via `with` blocks or fixture
teardown. Both call `.close()` for you.

---

## 9. `pytest.fixture` decorators with no parens

```python
@pytest.fixture          # ✓
def my_fixture(): ...

@pytest.fixture()        # ✓ also works
def my_fixture(): ...

@pytest.fixture(scope="session")   # ✓
def my_fixture(): ...
```

All three are valid. Pick a style and be consistent — we use `@pytest.fixture`
(no parens) when no arguments are passed.

---

## 10. Misunderstanding `parametrize` ID generation

When you don't pass `id=...`, pytest auto-generates ids. For complex types
they look like `test_x[obj0-obj1]`, which is unhelpful in failure reports.

Always pass explicit ids when readability matters:
```python
@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        pytest.param({"foo": 1}, 200, id="happy-path"),
        pytest.param({"foo": -1}, 422, id="negative-foo"),
    ],
)
```

---

## 11. xdist surprises

Things that break under `pytest -n auto`:

- **Tests sharing a single resource** (a single user-id, a hardcoded port).
- **Tests asserting on global counters** that other workers also touch.
- **`session` fixtures assumed to run once** — they run once *per worker*.

If a test is flaky only under xdist, suspect order-dependence or shared
state. Run `pytest --randomly-seed=N -n0` to reproduce serially.

---

## 12. Mocking the SUT

Don't.

```python
@responses.activate
def test_users_endpoint():
    responses.get("http://localhost:8000/users/1", json={"id": 1, "name": "X"})
    response = client.get("/users/1")
    assert response.json()["name"] == "X"     # ← you tested your mock
```

You've proven that `responses` works — not that your code does. Mocks are
for things you don't own. The SUT is exactly the thing the test should
exercise.

---

## 13. Importing inside test functions to "delay" import

```python
def test_x():
    from framework.clients import ApiClient   # only when needed
    ...
```

Sometimes legitimate (avoiding circular imports), often a sign of a deeper
design issue. Top-of-file imports are the default. We do this in
`examples/01_basics/` deliberately, to make the lesson sequence clear —
not as a pattern.

---

## 14. Using `time.sleep` to "wait for the server"

```python
client.post("/users", json=...)
time.sleep(2)                       # ✗ flaky AND slow
client.get("/users/1")
```

If the API is async, poll for the resource with bounded retries. If it's
sync, `sleep` shouldn't be needed. The framework's retry policy handles
transient failures; lean on it.

---

## 15. Not using virtual environments

Sounds basic — Java devs forget. Always operate inside `.venv/`. `uv run
<cmd>` and `make <target>` both handle this for you. Calling `pytest`
directly without activating the venv often picks up the system's Python
and gives confusing errors.

---

## 16. Writing tests that depend on the calendar

```python
def test_event_starts_today():
    assert get_event(...).start_date == date.today()
```

`date.today()` is non-deterministic. Use `freezegun`:

```python
from freezegun import freeze_time

@freeze_time("2025-01-15")
def test_event_starts_today():
    assert get_event(...).start_date == date(2025, 1, 15)
```

---

## 17. Catching too broadly

```python
try:
    response = client.get(...)
except Exception:                  # ✗ swallows EVERYTHING (KeyboardInterrupt, SystemExit, ...)
    pytest.fail("nope")
```

Catch the narrowest exception you can:

```python
except (ApiTimeoutError, ApiHttpError) as exc:
    pytest.fail(f"client failed: {exc}")
```

---

## 18. Misreading whitespace

Python uses indentation for blocks. Mixing tabs and spaces causes
`IndentationError` or, worse, silently-wrong code. Configure your editor
to insert 4 spaces. Our `ruff` config enforces this.

---

## 19. "It worked yesterday"

Almost always: a hidden state difference. Things to check, in order:
1. `git status` — uncommitted changes?
2. `.env` — did you change a secret/env-var?
3. SUT version — did you `git pull` the SUT separately?
4. `uv.lock` — `uv sync` hasn't been run after a dependency change?

---

## 20. Stating coverage without quality

100% coverage of nothing useful is worse than 60% of what matters. We set
`fail_under = 70` in `pyproject.toml` — that's a floor, not an aspiration.
Use coverage to find untested branches, not as a vanity metric.
