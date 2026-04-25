# Java ↔ Python Rosetta Stone

Side-by-side reference. Read it once cover-to-cover, keep it open while
writing your first tests.

---

## 1. Project layout & build

| Concept | Java (Maven) | Python (uv) |
|---------|--------------|-------------|
| Manifest | `pom.xml` | `pyproject.toml` |
| Lockfile | (effective POM) | `uv.lock` |
| Local cache | `~/.m2/repository` | `~/.cache/uv` |
| Install | `mvn install` | `uv sync --all-extras` |
| Add dep | edit `<dependencies>` + `mvn install` | `uv add <pkg>` |
| Run task | `mvn test` | `uv run pytest` (or `make test`) |
| Wrappers | `mvnw` | `uv` is a single binary; no wrapper needed |

---

## 2. Test runner & lifecycle

| Concept | Java (JUnit 5 / TestNG) | Python (pytest) |
|---------|-------------------------|-----------------|
| Test class | `class FooTest { ... }` | `class TestFoo:` (no `__init__`) — or just module functions |
| Test method | `@Test public void shouldX()` | `def test_should_x():` |
| Per-test setup | `@BeforeEach` | function-scoped fixture |
| Per-class setup | `@BeforeAll` | class-scoped fixture |
| Per-suite setup | `@BeforeSuite` (TestNG) | session-scoped fixture |
| Teardown | `@AfterEach`, etc. | code after `yield` in fixture |
| Filter by tag | `@Tag("smoke")` + Surefire `groups` | `@pytest.mark.smoke` + `pytest -m smoke` |
| Data-driven | `@ParameterizedTest @MethodSource` / `@DataProvider` | `@pytest.mark.parametrize(...)` |
| Disable test | `@Disabled("reason")` | `@pytest.mark.skip(reason=...)` |
| Conditional skip | `@EnabledIf` | `@pytest.mark.skipif(condition, reason=...)` |
| Expected exception | `assertThrows(IOException.class, () -> ...)` | `with pytest.raises(IOError): ...` |
| Test discovery | configured in pom (Surefire/Failsafe) | `test_*.py` / `*_test.py` (convention) |

---

## 3. Assertions

| Java (AssertJ / Hamcrest) | Python (`assertpy` + `assert`) |
|---------------------------|-------------------------------|
| `assertThat(x).isEqualTo(1)` | `assert_that(x).is_equal_to(1)` |
| `assertThat(x).isInstanceOf(Foo.class)` | `assert_that(x).is_instance_of(Foo)` |
| `assertThat(list).contains("a")` | `assert_that(list).contains("a")` |
| `assertThat(list).hasSize(3)` | `assert_that(list).is_length(3)` |
| `assertEquals(expected, actual)` | `assert actual == expected` |
| (chained) `.contains("a").doesNotContain("b")` | `.contains("a").does_not_contain("b")` |

---

## 4. HTTP client

| Concept | REST Assured | Our framework |
|---------|--------------|---------------|
| Build base | `given().baseUri("http://x").port(8080)` | `ApiClient(base_url="http://x:8080")` |
| Add header | `.header("X-Foo", "bar")` | `headers={"X-Foo": "bar"}` |
| Auth (Basic) | `.auth().preemptive().basic(u, p)` | `auth=BasicAuth(u, p)` |
| Auth (Bearer) | `.auth().oauth2(token)` | `auth=BearerAuth(token)` |
| Body (JSON) | `.contentType(JSON).body(payload)` | `json_body=payload` |
| Path params | `.pathParam("id", 1).get("/users/{id}")` | `f"/users/{uid}"` (use f-strings) |
| Query params | `.queryParam("k", "v")` | `params={"k": "v"}` |
| Send | `.when().get("/x")` | `client.get("/x")` |
| Status assertion | `.then().statusCode(200)` | `expect_status=200` |
| Body assertion | `.body("name", equalTo("a"))` | `assert response.json()["name"] == "a"` |
| Extract | `.extract().jsonPath().getString("token")` | `response.json()["token"]` |
| Timeout | `.config(...connectionTimeout(5000))` | `timeout=5` (seconds) |

---

## 5. Object mapping

| Concept | Java (Jackson) | Python (Pydantic v2) |
|---------|----------------|----------------------|
| POJO/model | `class User { @JsonProperty String name; }` | `class User(BaseModel): name: str` |
| Strict unknown fields | `@JsonIgnoreProperties(ignoreUnknown=false)` | `model_config = ConfigDict(extra="forbid")` |
| Nullable | `Optional<String> name` or default null | `name: str \| None = None` |
| Required + non-null | non-null annotation | no default → required |
| Validation | `@Email`, `@NotNull` (JSR-380) | `EmailStr`, `Field(min_length=1)`, validators |
| Parse JSON | `mapper.readValue(json, User.class)` | `User.model_validate(json_dict)` |
| Serialize | `mapper.writeValueAsString(user)` | `user.model_dump_json()` or `user.model_dump()` |
| Sub-models | nested `@JsonProperty` POJOs | nested `BaseModel` types |

---

## 6. Configuration

| Concept | Spring | Our framework |
|---------|--------|---------------|
| Profiles | `application-{profile}.yml` | `environments/<env>.yaml` |
| Active profile | `spring.profiles.active=dev` | `APP_ENV=dev` |
| Inject value | `@Value("${db.url}")` | `from framework.config import settings; settings.api_base_url` |
| Type-safe binding | `@ConfigurationProperties` | `class Settings(BaseSettings)` |
| Override at runtime | env var or `--spring....` flag | env var or `.env` |
| Secrets | Vault / env | env / Pydantic `SecretStr` |

---

## 7. Logging

| Concept | Java (SLF4J + Logback) | Python (structlog + stdlib logging) |
|---------|------------------------|-------------------------------------|
| Get a logger | `LoggerFactory.getLogger(MyClass.class)` | `get_logger(__name__)` |
| Levels | DEBUG, INFO, WARN, ERROR | DEBUG, INFO, WARNING, ERROR (note WARN→WARNING) |
| Structured | `kv("k", v)` (varies) | `log.info("event", k=v, ...)` |
| Output formats | XML config | code config — `LOG_JSON=true` for prod |
| MDC / correlation | `MDC.put("correlationId", id)` | contextvar in `framework/utils/correlation.py` |

---

## 8. Mocks

| Concept | Java | Python |
|---------|------|--------|
| Mock a class/method | Mockito (`when(...).thenReturn(...)`) | `unittest.mock` (`Mock(return_value=...)`) |
| Mock HTTP | WireMock | `responses` (sync) / `respx` (async) |
| Mock time | `@MockBean Clock` | `freezegun` |
| Spy | `Mockito.spy(...)` | `mocker.spy(...)` |
| Capture args | `ArgumentCaptor` | `mock.call_args` / `assert_called_with` |

---

## 9. Test data

| Concept | Java | Python |
|---------|------|--------|
| Random data | EasyRandom, Instancio | `Faker` |
| Object factory | builders, FixtureFactory | `factory_boy` |
| Property-based | jqwik | `Hypothesis` |
| Data files (JSON/CSV) | resource files | `tests/data/` + `pathlib` |

---

## 10. Reporting

| Concept | Java | Python |
|---------|------|--------|
| HTML report | Surefire HTML, Allure-TestNG | `pytest-html`, `allure-pytest` |
| JUnit XML | Surefire native | `pytest --junit-xml=...` |
| Allure | `allure-junit5` / `allure-testng` | `allure-pytest` (drop-in identical) |
| Steps | `@Step("description")` | `with allure.step("..."):` or `api_step()` |
| Attachments | `Allure.addAttachment(...)` | `allure.attach(...)` |

---

## 11. Parallel execution

| Concept | Java | Python |
|---------|------|--------|
| Parallel by class | `<parallel>classes</parallel>` (Surefire) | `pytest -n auto --dist=loadscope` |
| Parallel by method | `<parallel>methods</parallel>` | `pytest -n auto` (default) |
| Threads vs processes | threads (JVM) | processes (xdist forks workers) |
| Shared session state | static fields | session-scoped fixtures (per-worker!) |

---

## 12. Common patterns

| Java | Python |
|------|--------|
| `try-with-resources` | `with` (context manager) |
| `try { } finally { }` for cleanup | `try: ... finally: ...` OR fixture `yield` |
| `Optional<T>` | `T \| None` |
| `Stream.map(...).filter(...).collect(...)` | list comprehensions, `[f(x) for x in xs if ...]` |
| `IntStream.range(0, n)` | `range(n)` |
| `String.format("%s=%d", k, v)` | f-strings: `f"{k}={v}"` |
| `static` methods | module-level functions; `@staticmethod` for class methods |
| `final` (immutable) | no language equivalent; use `Final[T]` from `typing` |
| Checked exceptions | none; all exceptions are unchecked |
| `equals` / `hashCode` | `__eq__` / `__hash__` (or `@dataclass` for free) |
| `toString()` | `__repr__` / `__str__` |
| Interfaces | `Protocol` (structural), `ABC` (nominal) |
| `package com.example.foo;` | imports / `__init__.py` per directory |

---

## 13. Quick syntax cheat sheet

```python
# Type hints — required for the framework, optional for tests
def f(x: int, y: str = "default") -> bool: ...

# Conditional expression
result = "yes" if condition else "no"

# List comprehension
ids = [user.id for user in users if user.role == "admin"]

# Dict comprehension
by_id = {u.id: u for u in users}

# Multiple assignment
host, port = "localhost", 8000

# Unpacking
first, *rest = [1, 2, 3, 4]    # first=1, rest=[2,3,4]

# Walrus (assign within expression)
if (data := response.json()) and "id" in data: ...

# F-strings (templating)
print(f"user {user.id}: {user.name!r}")    # !r → repr()
```

---

## 14. The few things Python does *better* for tests

- **Fixture composition** — no inheritance trees.
- **`parametrize`** — denser than `@DataProvider` / `@MethodSource`.
- **`assert` rewriting** — no fluent lib needed for great messages.
- **`with` for setup/teardown** — same scope, no class boilerplate.
- **List/dict comprehensions** — concise data shaping for assertion prep.
- **Duck typing** — easier mocking, easier ad-hoc strategies.

## And the few things Java does better

- **Compile-time errors** — Python's mypy catches a lot but not everything.
- **Refactoring tools** — Python's are good, IntelliJ's are great.
- **Threading vs forking** — JVM threads are cheaper than xdist processes.
- **Standard project layout** — Maven enforces; Python is a bit fragmented.
