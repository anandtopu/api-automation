# api-automation-framework

A production-grade Python API test automation framework — built so an
**experienced Java automation engineer can grok it in one week**.

It is two things at once:
- A **reusable framework** (`src/framework/`) for testing real APIs.
- A **learning curriculum** (`docs/` + `examples/`) structured day-by-day.

---

## What's in the box

| Layer | Tech | Purpose |
|-------|------|---------|
| Test runner | **pytest** + xdist + rerunfailures + html + asyncio + cov | Discovery, fixtures, parallelism, reports |
| Sync HTTP | **requests** wrapped by `framework.clients.ApiClient` | 90% of tests |
| Async HTTP | **httpx** wrapped by `framework.clients.AsyncApiClient` | Fan-out / concurrency |
| GraphQL | **gql** + custom `framework.clients.GraphQLClient` | Same auth/retry as REST |
| Auth | Pluggable strategies — Basic, ApiKey, Bearer, OAuth2 | Strategy pattern |
| Validation | **Pydantic v2** + **jsonschema** | Typed responses + contract checks |
| Mocking | **responses** (sync) + **respx** (async) | External-dep mocks |
| Test data | **factory_boy** + **Faker** | Realistic, unique payloads |
| Performance | **Locust** | Headless or interactive load tests |
| Contract | **Pact** stub | Consumer-driven contracts |
| Reporting | **Allure** + **pytest-html** | Both, side by side |
| Config | **Pydantic Settings** + per-env YAML + `.env` | Three-tier resolution |
| Logging | **structlog** + **rich** | JSON in CI, pretty locally |
| Lint / fmt / type | **ruff** + **mypy** | Single fast tool + strict types |
| Hooks | **pre-commit** | Auto-runs on `git commit` |
| Package mgmt | **uv** | 10–100× faster than pip |
| CI | **GitHub Actions** + **Jenkinsfile** | Both shipped |
| SUT | **FastAPI** + Strawberry GraphQL + Docker | Local sandbox to test against |

Read [docs/decisions.md](docs/decisions.md) for *why* each was chosen.

---

## Quick start

> Prereqs: **Python 3.12+** and **uv** ([install](https://docs.astral.sh/uv/getting-started/installation/)).
> Docker is optional (used only for the containerized SUT).

```bash
# 1. Install everything
make install                    # uv sync --all-extras + pre-commit install

# 2. Start the System Under Test (in another terminal)
make sut-up                     # serves http://localhost:8000

# 3. Run the smoke test
make smoke                      # → 3 passed in ~1.5s

# 4. Run the full suite in parallel
make parallel                   # uses all CPU cores

# 5. Generate + open the Allure report
make report                     # requires the allure CLI on PATH
```

`make help` lists every target.

---

## Repository layout

```
.
├── src/framework/         ← THE FRAMEWORK — read this
│   ├── clients/           ApiClient (sync), AsyncApiClient (httpx), GraphQLClient
│   ├── auth/              BasicAuth, ApiKeyAuth, BearerAuth, OAuth2Auth + protocol
│   ├── models/            Pydantic v2 models (User, Post, Token)
│   ├── validators/        JSON Schema + assertpy helpers
│   ├── factories/         factory_boy + Faker generators
│   ├── config/            Settings + per-environment YAML
│   ├── reporting/         Allure helpers
│   └── utils/             logger, correlation IDs
│
├── tests/                 ← REAL tests against the SUT
│   ├── api/               REST coverage (CRUD, auth, schema, retry, mocks)
│   ├── graphql/           GraphQL coverage
│   ├── async_api/         async/concurrent coverage
│   ├── contract/          Pact stub
│   ├── performance/       Locust file
│   └── data/schemas/      JSON Schemas
│
├── examples/              ← LEARN BY READING — 7 lessons in order
│   ├── 01_basics/         first request
│   ├── 02_fixtures/       fixtures, scopes, teardown
│   ├── 03_parametrize/    data-driven testing
│   ├── 04_models/         Pydantic v2
│   ├── 05_auth/           strategy pattern
│   ├── 06_mocks/          responses + respx
│   └── 07_advanced/       async fan-out
│
├── docs/                  ← THE 1-WEEK CURRICULUM
│   ├── 01_setup_and_first_test.md           Day 1
│   ├── 02_pytest_fundamentals.md            Day 2
│   ├── 03_http_clients_and_models.md        Day 3
│   ├── 04_auth_and_config.md                Day 4
│   ├── 05_factories_mocks_and_negative.md   Day 5
│   ├── 06_async_graphql_contract_perf.md    Day 6
│   ├── 07_reporting_ci_and_shipping.md      Day 7
│   ├── architecture.md                      reference: layout + lifecycle
│   ├── decisions.md                         mini-ADRs for every choice
│   ├── java_to_python_rosetta.md            side-by-side cheat sheet
│   ├── best_practices.md                    30 patterns + why
│   ├── troubleshooting.md                   common failures + fixes
│   └── pitfalls.md                          things Java devs trip on
│
├── sut/                   ← FastAPI System Under Test (local sandbox)
├── .github/workflows/     ← GitHub Actions (tests + nightly regression)
├── Jenkinsfile            ← Jenkins declarative pipeline (mirror of GH Actions)
├── pyproject.toml         ← deps + pytest/ruff/mypy/coverage config
├── Makefile               ← `make help` for the full list of targets
├── .pre-commit-config.yaml
├── .env.example
└── README.md              ← you are here
```

---

## The 1-week learning path

| Day | Focus | Doc | Hands-on |
|----:|-------|-----|----------|
| **1** | Setup, layout, first test | [01_setup_and_first_test.md](docs/01_setup_and_first_test.md) | `make smoke` passes |
| **2** | Pytest fundamentals — fixtures, scopes, parametrize | [02_pytest_fundamentals.md](docs/02_pytest_fundamentals.md) | `pytest examples/02_fixtures/` |
| **3** | HTTP clients, Pydantic, JSON Schema | [03_http_clients_and_models.md](docs/03_http_clients_and_models.md) | `pytest examples/04_models/` |
| **4** | Auth strategies + layered config | [04_auth_and_config.md](docs/04_auth_and_config.md) | write a custom auth strategy |
| **5** | Factories, mocks, negative testing | [05_factories_mocks_and_negative.md](docs/05_factories_mocks_and_negative.md) | `pytest examples/06_mocks/` |
| **6** | Async, GraphQL, contract, perf | [06_async_graphql_contract_perf.md](docs/06_async_graphql_contract_perf.md) | run Locust headless |
| **7** | Reporting + CI + shipping | [07_reporting_ci_and_shipping.md](docs/07_reporting_ci_and_shipping.md) | green CI + Allure |

Estimated effort: **~3 hours/day** for an experienced Java automation
engineer. Less if you skim; more if you dig into the framework source.

---

## Common commands

```bash
make help                 # every available target
make install              # bootstrap (uv sync + pre-commit)
make sut-up               # start the FastAPI SUT
make sut-docker           # ... or via Docker
make sut-docker-down      # stop the Docker SUT

make test                 # full suite, serial
make smoke                # @smoke marker only (PR-fast)
make regression           # @regression marker, parallel
make parallel             # everything, parallel
make examples             # only the learning examples

make lint                 # ruff check
make format               # ruff format + auto-fix
make typecheck            # mypy
make check                # lint + typecheck

make report               # generate + open Allure
make clean                # remove build/ caches
```

---

## Marker policy

| Marker | When it runs | Purpose |
|--------|--------------|---------|
| `smoke` | Every PR | Critical path, < 30s |
| `regression` | Every PR (parallel) | Functional coverage, < 5min |
| `slow` | Nightly only | Heavy/long-running tests |
| `auth` | On demand | Auth-strategy coverage |
| `graphql` | On demand | GraphQL endpoint coverage |
| `async_api` | On demand | Async client coverage |
| `contract` | Nightly only | Pact verification |
| `negative` | Always | 4xx/5xx/error-shape coverage |

Defined in `pyproject.toml` under `[tool.pytest.ini_options].markers` with
`--strict-markers` enforced — typos fail collection.

---

## Adopting in your real project

1. Replace `sut/` with the URL of your real API (just delete `sut/` and
   set `API_BASE_URL` in CI / `.env`).
2. Update `src/framework/config/environments/{staging,prod}.yaml` with your URLs.
3. Add CI secrets (`API_PASSWORD`, `API_KEY`, `OAUTH_CLIENT_SECRET`).
4. Replace the seed `User`/`Post` Pydantic models with your real domain.
5. Decide your marker policy (smoke vs regression vs nightly).
6. Wire Allure publishing to your reporting host.

---

## Contributing patterns

When adding tests, follow [docs/best_practices.md](docs/best_practices.md).
When stuck, check [docs/troubleshooting.md](docs/troubleshooting.md) and
[docs/pitfalls.md](docs/pitfalls.md). When wondering "why this tool", read
[docs/decisions.md](docs/decisions.md). When confused by a Python idiom, the
[Java↔Python Rosetta](docs/java_to_python_rosetta.md) probably has it.

---

## License

MIT.
