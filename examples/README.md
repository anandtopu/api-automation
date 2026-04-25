# Examples — Progressive Learning Path

Each numbered folder is a self-contained mini-lesson. Read them in order;
later folders build on earlier ones.

| # | Folder | What you'll learn | Java analogue |
|---|--------|-------------------|---------------|
| 01 | `01_basics/` | First request, asserting status & body | `RestAssured.given().when().get()` |
| 02 | `02_fixtures/` | pytest fixtures, scopes, teardown | `@BeforeEach`, `@BeforeAll`, dependency injection |
| 03 | `03_parametrize/` | Data-driven testing | TestNG `@DataProvider`, JUnit 5 `@ParameterizedTest` |
| 04 | `04_models/` | Pydantic models for typed responses | Jackson + POJOs + Bean Validation |
| 05 | `05_auth/` | Plugging in auth strategies | `RestAssured.preemptive().basic(...)` |
| 06 | `06_mocks/` | Mocking external HTTP with `responses` | WireMock, MockServer |
| 07 | `07_advanced/` | Async fan-out with httpx | Java concurrent rest calls (CompletableFuture) |

Run any example:
```bash
uv run pytest examples/01_basics/ -v
```

Or run them all:
```bash
make examples
```

**Important**: examples assume the SUT is up — start it with `make sut-up`
in another terminal first.
