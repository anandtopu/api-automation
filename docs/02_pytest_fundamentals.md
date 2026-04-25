# Day 2 — pytest fundamentals

## Goal

By end of day:
- You can read any pytest file without staring at it.
- You can write fixtures with the right scope.
- You can parametrize tests cleanly.

Reading time: ~45 min. Hands-on: ~90 min.

---

## 1. Test discovery — pytest's killer feature

pytest finds tests with **convention, not configuration**:
- Files named `test_*.py` or `*_test.py`.
- Functions named `test_*`.
- Classes named `Test*` (no `__init__`!).

No annotations needed. A function is a test if its name starts with `test_`.

Run modes:
```bash
pytest                                  # everything
pytest tests/api                        # one directory
pytest tests/api/test_users_crud.py     # one file
pytest tests/api/test_users_crud.py::test_list_users_returns_seeded_data   # one test
pytest -k "users and not negative"      # name-based filter (substring)
pytest -m smoke                         # marker-based filter
pytest -n auto                          # parallel across all CPU cores (xdist)
pytest --lf                             # only the tests that failed last run
pytest --ff                             # failed first, then the rest
pytest -x                               # stop at first failure
pytest -v                               # verbose — show each test name
pytest -s                               # don't capture stdout (see prints / pdb)
```

---

## 2. Assertions — `assert` is the API

Java:
```java
assertThat(response.statusCode()).isEqualTo(200);
```

Python:
```python
assert response.status_code == 200
```

Plain `assert` works because pytest **rewrites the bytecode** at collection
time so failures show the operand values, not just `assert False`. You don't
need a fluent assertion library to get good error messages.

But fluent assertions are nicer when chained — we use `assertpy`:
```python
from framework.validators import assert_that
assert_that(response.json())
    .contains_key("id", "name", "email")
    .does_not_contain_value("admin")
```

**Rule of thumb:** plain `assert` for one-liners; `assert_that` for chains.

---

## 3. Fixtures — the heart of pytest

A fixture is **lazy, named, reusable setup**. Tests get fixtures by **listing
them as parameters**.

### Form

```python
@pytest.fixture
def my_thing():
    setup()          # runs before the test
    yield value      # control passes to the test
    teardown()       # runs after the test, even on failure
```

### Scope

| Scope | Recreated per | When to use |
|-------|--------------|-------------|
| `function` (default) | each test | mutable state, default choice |
| `class` | each test class | tests grouped by class share setup |
| `module` | each `.py` file | expensive, file-local |
| `package` | each package (`__init__.py`) | rare |
| `session` | once per `pytest` invocation | very expensive, immutable |

### Example: scope progression

```python
@pytest.fixture                          # function — fresh for every test
def fresh_client():
    c = ApiClient()
    yield c
    c.close()

@pytest.fixture(scope="session")         # session — built once, reused everywhere
def shared_auth():
    return BearerAuth(mint_jwt())
```

### Compose, don't inherit

A fixture can request other fixtures by listing them as parameters. This is
how the framework chains: `auth_client` requests `bearer_auth`, which
requests `oauth2_auth`. Each layer is independently testable.

### Generator fixtures vs return fixtures

Two flavors:
```python
@pytest.fixture
def value():
    return 42                # no teardown needed

@pytest.fixture
def resource():
    r = open(...)            # setup
    yield r                  # test runs
    r.close()                # teardown — runs even on failure
```

The `yield` form is used when you have setup *and* teardown. Functionally
the same as JUnit's `@BeforeEach` + `@AfterEach`, but co-located.

---

## 4. autouse — fixtures that always run

Set `autouse=True` to inject a fixture into every test in scope without
requiring it to be requested:

```python
@pytest.fixture(autouse=True)
def _correlation_id():
    cid = new_correlation_id()
    yield cid
```

Use sparingly — autouse fixtures are invisible to the test author, so they
make tests harder to read. They're best for cross-cutting concerns:
correlation IDs, log capture, time freezing.

---

## 5. conftest.py — fixtures shared across files

`conftest.py` is auto-discovered. Anything defined in it is available to all
tests in the same directory and below. The hierarchy:

```
tests/conftest.py            ← shared by everything in tests/
tests/api/conftest.py        ← additionally shared inside tests/api/
tests/api/test_users.py      ← test-only fixtures here
```

This is pytest's "BaseTest class" replacement, but better because:
- Tests don't extend anything.
- You can override a parent fixture in a child conftest just by redefining it.
- Composition, not inheritance.

---

## 6. Markers — labels for filtering

Markers are tags. Define them in `pyproject.toml` (we have, under
`[tool.pytest.ini_options].markers`), apply with `@pytest.mark.<name>`:

```python
@pytest.mark.smoke
def test_critical(): ...

@pytest.mark.regression
def test_full_flow(): ...

@pytest.mark.parametrize("uid", [1, 2])
@pytest.mark.negative
def test_thing(uid): ...
```

Run with `-m`:
```bash
pytest -m smoke
pytest -m "regression and not slow"
pytest -m "auth or graphql"
```

We have `--strict-markers` enabled — a typo'd marker fails collection
*immediately*. No silent dead-code markers.

---

## 7. parametrize — data-driven tests

```python
@pytest.mark.parametrize(
    ("user_id", "expected"),
    [
        pytest.param(1, 200, id="seeded-1"),
        pytest.param(99999, 404, id="missing"),
    ],
)
def test_user(user_id, expected):
    assert get_user(user_id).status_code == expected
```

Stacked parametrize → cross product:

```python
@pytest.mark.parametrize("uid", [1, 2])
@pytest.mark.parametrize("role", ["admin", "user"])
def test_x(uid, role):
    ...   # 4 tests: (1, admin), (1, user), (2, admin), (2, user)
```

**TestNG `@DataProvider` parallel:** identical concept; pytest's syntax is
just denser.

---

## 8. Hooks — when fixtures aren't enough

`conftest.py` can define hooks that pytest calls during the run:

```python
def pytest_collection_modifyitems(config, items):
    for item in items:
        if "/contract/" in str(item.path):
            item.add_marker(pytest.mark.contract)

def pytest_configure(config):
    log.info("session starting", env=settings.app_env)
```

Reach for hooks when you want behavior across *all* tests at the framework
level. Tests should still feel declarative.

---

## 9. End-of-day checklist

- [ ] You can explain what `function` vs `session` scope changes.
- [ ] You understand why we have `tests/conftest.py` AND `tests/api/conftest.py`.
- [ ] You know the difference between `-k` and `-m`.
- [ ] You ran `pytest examples/02_fixtures/ -v` and read the output.

**Tomorrow:** the framework's HTTP client, Pydantic models, JSON Schema —
the layer that makes tests look declarative.
