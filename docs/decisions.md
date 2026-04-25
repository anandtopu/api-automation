# Tool Decisions (mini-ADRs)

Each section follows: **Decision → Why → Alternatives considered → Tradeoffs**.

---

## ADR-001: Test runner — pytest

**Decision:** pytest as the runner; no `unittest`, no Robot Framework.

**Why:**
- De facto standard. Every Python team uses it.
- Plugin ecosystem (`xdist`, `rerunfailures`, `html`, `allure-pytest`,
  `asyncio`, `mock`, `dotenv`).
- Fixture model > inheritance-based setup. Composition wins.
- `assert` rewriting gives readable failures without a fluent assert lib.

**Alternatives:**
- `unittest`: stdlib but ceremonious; no fixtures; class-based only.
- Robot Framework: keyword-driven; great for non-coders; verbose for engineers.
- behave/pytest-bdd: Cucumber-style; useful when stakeholders read tests; otherwise overhead.

**Tradeoffs:**
- pytest has *too many* plugins; the wrong combo can introduce subtle
  conflicts. We pin a curated set in `pyproject.toml`.

---

## ADR-002: Sync HTTP client — `requests`

**Decision:** `requests` is the default sync HTTP client.

**Why:**
- Most-used Python HTTP library; everyone recognizes the API.
- Stable, well-documented, huge ecosystem (`responses` for mocking, etc.).

**Alternatives:**
- `httpx` (sync mode): more modern, HTTP/2, but ecosystem still smaller.
- `urllib3` directly: too low-level for tests.

**Tradeoffs:**
- `requests` is in maintenance mode (no major new features). Acceptable —
  it's stable and feature-complete for our needs.

---

## ADR-003: Async HTTP client — `httpx`

**Decision:** `httpx.AsyncClient` for async tests.

**Why:**
- Same look-and-feel as `requests`, easier mental jump.
- Mature `respx` mocking library.
- HTTP/2 support out of the box.

**Alternatives:**
- `aiohttp`: older, more idiomatic for high-concurrency servers, less for
  tests.

**Tradeoffs:**
- We now have two HTTP libs to track for security updates. Mitigated by
  having both behind the same `ApiResponse` wrapper.

---

## ADR-004: Package manager — uv

**Decision:** `uv` over Poetry, pip-tools, pip-only.

**Why:**
- 10–100× faster than the alternatives.
- Single tool replaces `pyenv` + `venv` + `pip` + `pip-tools`.
- Lockfile is stable and human-readable.
- Maintained by Astral (same team as ruff) — well funded, growing fast.

**Alternatives:**
- Poetry: mature, popular, but slow and historically unstable for monorepos.
- pip-tools: works fine, but no Python install management.
- Hatch: comparable scope; smaller community.

**Tradeoffs:**
- Newer tool — fewer Stack Overflow hits than Poetry. But the docs are
  good and the CLI surface is small.

---

## ADR-005: Validation — Pydantic v2 + jsonschema

**Decision:** Pydantic models for typed responses; `jsonschema` for
contract-first validation.

**Why:**
- Pydantic gives IDE autocomplete + aggregated validation errors + dirt-fast
  parsing.
- `jsonschema` is language-agnostic — when the API team owns the schema,
  consume *that* rather than maintaining a parallel model.

**Alternatives:**
- `marshmallow`: older, slower, more boilerplate.
- `attrs` + `cattrs`: lower-level; less ergonomic for HTTP responses.
- Hand-rolled `dict` validation: flaky, unreadable, no IDE help.

**Tradeoffs:**
- Pydantic v2 pulled in `pydantic-core` (Rust) — installs are bigger but
  validation is faster.

---

## ADR-006: Config — Pydantic Settings + per-env YAML + `.env`

**Decision:** Three-tier resolution (env > YAML > defaults).

**Why:**
- Type coercion + validation for free.
- YAML defaults are diffable in code review; secrets stay in env vars.
- Same model works in dev, CI, and prod.

**Alternatives:**
- `dynaconf`: more features, more ceremony.
- Plain `os.environ`: no types, no validation, no centralization.
- `python-decouple`: simpler but no Pydantic integration.

**Tradeoffs:**
- Two layers (YAML + env) means a minor cognitive hop when tracing why a
  value is what it is. Mitigated by `Settings.load()` being the only
  entry point.

---

## ADR-007: Assertions — `assert` + `assertpy`

**Decision:** Plain `assert` for one-liners; `assertpy.assert_that` for
chains and fluent comparisons.

**Why:**
- pytest's assert-rewriting gives great messages without any library.
- `assertpy` reads like Hamcrest/AssertJ, comfortable for Java devs.
- Both work side-by-side; tests pick what fits.

**Alternatives:**
- `unittest.TestCase` assertions: ceremonious; require class-based tests.
- `expects`: less mature than assertpy.
- `hamcrest`: ports of the Java lib; less Pythonic.

---

## ADR-008: Reporting — Allure + pytest-html (both)

**Decision:** Emit Allure results AND a self-contained pytest-html report.

**Why:**
- Allure is the rich, history-aware report Java devs already know.
- pytest-html is a single-file HTML — perfect as a CI artifact for quick
  inspection without standing up Allure infrastructure.

**Alternatives:**
- Allure only: requires the Allure CLI to view, friction for ad-hoc reads.
- ReportPortal: powerful but heavyweight; multi-team product.

---

## ADR-009: Mocking — `responses` (sync) + `respx` (async)

**Decision:** `responses` for `requests`, `respx` for `httpx`. No
WireMock or stand-alone mock servers.

**Why:**
- In-process mocks → no boot time, no port conflicts.
- Direct integration with their respective HTTP libraries.

**Alternatives:**
- WireMock: out-of-process; great for cross-language test suites; overkill
  for a single-language framework.
- `unittest.mock` directly on the HTTP layer: brittle, leaks
  implementation details.

---

## ADR-010: CI — GitHub Actions + Jenkinsfile (both)

**Decision:** Ship both. GH Actions is the modern default; many enterprises
still run Jenkins.

**Why:**
- Most teams adopting this framework will use one or the other; offering
  both means the framework drops in regardless.
- The two configs are intentionally near-identical so divergence is obvious.

---

## ADR-011: Test data — `factory_boy` + `Faker`

**Decision:** Realistic, randomized payloads via `factory_boy` over
hardcoded dicts.

**Why:**
- Eliminates "test pollution" from collisions on hardcoded values.
- Highlights which fields a test *cares about* (the overrides) vs which
  are noise (the defaults).

**Alternatives:**
- Hardcoded dicts: brittle, copy-pasted, collision-prone.
- `Hypothesis`: property-based testing — powerful but a different paradigm;
  worth adopting later, not in week 1.

---

## ADR-012: Linting/format/types — ruff + mypy

**Decision:** ruff for lint+format, mypy for static types.

**Why:**
- ruff replaces black, isort, flake8, pylint with a single fast tool.
- mypy gives Java-grade type safety to the framework code.

**Alternatives:**
- `pyright`: comparable, faster, but mypy has wider plugin support.
- `pyflakes`/`pylint` separately: slower, more config.

---

## What we explicitly didn't ship

- **No BDD** — pytest tests are already readable; Cucumber-style adds
  ceremony without business stakeholder reads.
- **No DB validation hooks** — too project-specific; teams add their own.
- **No screenshot/UI capture** — this is an API framework, not a Selenium
  framework.
