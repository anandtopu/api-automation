# Day 3 — HTTP clients, Pydantic models, JSON Schema

## Goal

You leave Day 3 able to:
- Read `framework/clients/api_client.py` end-to-end.
- Use `ApiResponse` confidently.
- Define a Pydantic response model and validate against it.
- Validate JSON payloads against a JSON Schema.

Reading time: ~45 min. Hands-on: ~120 min.

---

## 1. The HTTP client landscape in Python

| Library | Purpose | When to use |
|---------|---------|-------------|
| `requests` | The de facto sync client | 90% of tests; what your team probably knows |
| `httpx` | sync + async, HTTP/2, modern API | Async tests; new codebases |
| `aiohttp` | Async-only | Specialized; same niche as httpx |
| `urllib3` | Lower-level, used by requests | Don't reach for it directly |

We use **requests** as the primary client and **httpx** for async tests, both
wrapped behind the same `ApiResponse` so test code is library-agnostic.

**Java parallel — REST Assured / OkHttp:**
| REST Assured | Our framework |
|---|---|
| `given().baseUri(...)` | `ApiClient(base_url=...)` |
| `.auth().preemptive().basic(u, p)` | `ApiClient(auth=BasicAuth(u, p))` |
| `.when().get("/x")` | `client.get("/x")` |
| `.then().statusCode(200)` | `expect_status=200` (raises on mismatch) |
| `.body("name", equalTo("a"))` | `assert_that(r.json()["name"]).is_equal_to("a")` |

---

## 2. The framework's `ApiClient` — what it adds

Reading `src/framework/clients/api_client.py`, you'll see it does five things
beyond raw `requests`:

1. **URL composition** — joins `base_url` + `path` correctly.
2. **Pluggable auth** — `auth.apply(headers)` is called per request.
3. **Retries** — only on transient failures (5xx, network errors), never on 4xx.
4. **Correlation IDs** — every request carries one for cross-system tracing.
5. **Allure attachments** — the request and response (with secrets redacted)
   are attached to the report for any failure.

The result: tests stay declarative.

```python
client.get("/users/1", expect_status=200).json()
```

vs. the raw equivalent:

```python
response = requests.get(
    f"{BASE_URL}/users/1",
    timeout=10,
    headers={
        "X-Correlation-Id": str(uuid.uuid4()),
        "X-API-Key": os.environ["API_KEY"],
    },
)
if response.status_code != 200:
    raise AssertionError(f"got {response.status_code}: {response.text}")
data = response.json()
```

---

## 3. `ApiResponse` — the universal response wrapper

```python
@property def status_code(self) -> int
@property def headers(self) -> dict[str, str]
@property def text(self) -> str
@property def content(self) -> bytes
def json(self) -> Any
elapsed_ms: float           # measured by the framework, not the server
request_method: str         # echoes the verb used
request_url: str            # full URL after base_url join
```

This is what makes the sync client and the async client interchangeable —
tests assert against the same shape regardless of the underlying library.

---

## 4. Pydantic v2 — typed responses

A Pydantic model is the Python equivalent of a Jackson-annotated POJO **plus**
JSR-380 validation, in one class:

```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Literal

class User(BaseModel):
    model_config = ConfigDict(extra="forbid")     # reject unknown fields

    id: int
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr                                # validates format
    role: Literal["admin", "user"]                 # restricted enum-like
```

Use it in a test:

```python
raw = client.get("/users/1").json()
user = User.model_validate(raw)             # raises ValidationError on mismatch
assert user.role == "admin"                 # ← typed, autocompleted by IDE
```

**Why this matters more than it seems:**
- A drifted API field (`emai` vs `email`) fails *at parse time*, not 4 lines
  later inside an obscure assertion.
- Errors are aggregated — Pydantic tells you *every* problem at once.
- The IDE knows `user.role` exists; raw `dict[str, Any]` gives you nothing.

### `extra` setting tradeoff

| Setting | Behavior | Use when |
|---------|----------|----------|
| `forbid` | Unknown fields → error | You want to catch schema drift |
| `ignore` (default) | Unknown fields → silently dropped | Loose contracts; production code |
| `allow` | Unknown fields → preserved on the model | You're forwarding the payload |

We default to `forbid` in test models because catching API drift is the
high-value behavior.

---

## 5. JSON Schema — the language-agnostic alternative

When the API team owns a published JSON Schema, validate against *that*
rather than maintaining a parallel Pydantic model.

```python
from framework.validators import validate_response_schema

response = client.get("/users/1")
validate_response_schema(response, "user.json")     # loads tests/data/schemas/user.json
```

Schemas live in `tests/data/schemas/`. Use `$ref` to compose:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "UsersList",
  "type": "array",
  "items": { "$ref": "user.json" }
}
```

### Pydantic vs JSON Schema — which to use?

| Pydantic | JSON Schema |
|----------|-------------|
| Best when *you* own the model | Best when the API team owns the contract |
| Typed at Python layer (IDE help) | Language-agnostic (shared with Java/JS) |
| One-line round-trip serialization | Validation only |
| Faster (compiled validators) | Slower, but more flexible |

In practice, use **both** — Pydantic for typed convenience inside the test,
JSON Schema for "this matches the published contract" assertions.

---

## 6. Hands-on exercises

1. Open `examples/04_models/test_pydantic_models.py`. Add a new test that
   POSTs a user with `extra` fields in the payload and asserts the SUT
   doesn't echo them back. Use `User.model_validate()` + `extra="forbid"`.

2. In `tests/data/schemas/`, write a `post.json` schema for the Post model.
   Add a test that validates the `/users/1/posts` response against it.

3. Read `src/framework/clients/api_client.py` line by line. Map each section
   to a section of this doc.

---

## 7. End-of-day checklist

- [ ] You can describe what `expect_status` does and why.
- [ ] You understand the `extra="forbid"` tradeoff.
- [ ] You wrote a JSON Schema and used it in a test.
- [ ] You ran `pytest examples/04_models/ -v` and inspected the output.

**Tomorrow:** auth strategies and configuration management — the parts that
hurt the most when teams skip them.
