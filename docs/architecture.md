# Architecture

## High-level diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                              Tests                                │
│                                                                   │
│   tests/api/test_users_crud.py          examples/04_models/...    │
│            │                                    │                 │
│            └──── requests fixtures ─────────────┘                 │
│                          │                                        │
│                          ▼                                        │
│   ┌───────────────────────────────────────────────────────────┐  │
│   │              tests/conftest.py (root)                      │  │
│   │  • _sut_must_be_up    • bearer_auth                        │  │
│   │  • _correlation_id    • anon_client / auth_client          │  │
│   └───────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                            │  uses
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                  src/framework/  (the framework)                  │
│                                                                   │
│   ┌──────────┐  ┌──────────┐  ┌────────┐  ┌──────────┐  ┌─────┐  │
│   │ clients/ │  │  auth/   │  │ models/│  │validators│  │utils│  │
│   │ApiClient │  │BasicAuth │  │ User   │  │schema.py │  │log  │  │
│   │AsyncCli  │  │BearerAuth│  │ Post   │  │assertion │  │corr │  │
│   │GraphQLCl │  │OAuth2Auth│  │ Token  │  │  s.py    │  │     │  │
│   └────┬─────┘  └─────┬────┘  └────────┘  └──────────┘  └─────┘  │
│        │              │                                           │
│        ▼              ▼                                           │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────┐      │
│   │ retry.py │  │ config/  │  │factories/│  │ reporting/  │      │
│   │ tenacity │  │settings  │  │UserFact  │  │allure_help  │      │
│   └──────────┘  │ +YAML/.env│ │PostFact  │  └─────────────┘      │
│                 └──────────┘  └──────────┘                        │
└──────────────────────────────────────────────────────────────────┘
                            │  HTTP
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                            sut/   (FastAPI app)                   │
│                                                                   │
│   /health   /users   /posts   /secure/*   /oauth/token            │
│   /graphql  /admin/reset   /flaky   /slow                         │
│                                                                   │
│                In-memory store (sut/db.py)                        │
└──────────────────────────────────────────────────────────────────┘
```

## Request lifecycle (sync)

```
test calls client.get("/users/1", expect_status=200)
   │
   ├─► ApiClient.request("GET", "/users/1", ...)
   │     │
   │     ├─► merge default headers
   │     ├─► attach X-Correlation-Id (from contextvar)
   │     ├─► auth.apply(headers)               ← strategy pattern
   │     │
   │     └─► self._send_with_retry(...)
   │           │  (tenacity wrapper)
   │           │
   │           └─► self._send_once(...)
   │                 │
   │                 ├─► requests.Session.request(...)
   │                 ├─► measure elapsed_ms
   │                 ├─► attach req+resp to Allure (with secrets redacted)
   │                 └─► return ApiResponse(raw, elapsed_ms, ...)
   │
   ├─► if response.status_code not in expect_status: raise ApiHttpError
   │
   └─► return ApiResponse to test
```

## Layering principles

1. **Tests depend on the framework, never on raw `requests` or `httpx`.**
   This is what lets us swap libraries (or add OpenTelemetry, or replay in
   a different runtime) without touching test code.

2. **The framework depends on stdlib + a few well-chosen libs.** No
   transitive dependency chains we don't control.

3. **The SUT is independent of both.** It exists only to give tests a
   target. Real teams replace it with their actual API URL.

## Extension points

| Want to add… | Touch |
|--------------|-------|
| A new auth scheme | `src/framework/auth/<scheme>.py`, implement `apply(headers)` |
| A new HTTP transport (gRPC, SOAP) | `src/framework/clients/<name>_client.py`, return `ApiResponse` |
| A new reporting backend (TestRail, Xray) | `src/framework/reporting/<backend>.py` + a hook in `conftest.py` |
| Test data for a new resource | `src/framework/factories/<resource>_factory.py` |
| A new environment | `src/framework/config/environments/<env>.yaml` + add to the `Literal` in `settings.py` |
| Custom assertion | `src/framework/validators/assertions.py` |

## What we deliberately did NOT build

- **A page object / scenario object layer.** Overkill for an API framework;
  factories + Pydantic models cover the same need.
- **A custom test runner.** pytest is the runner. Custom runners create
  job security, not value.
- **A YAML/JSON test description language.** Tests are Python. Anyone
  trying to invent "BDD-but-in-yaml" is reinventing pytest, badly.
- **A built-in DB validation hook.** Easy to add per-project; varies too
  much between teams to ship a default.
