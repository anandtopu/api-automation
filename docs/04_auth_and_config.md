# Day 4 — Auth and configuration

## Goal

By end of day:
- You understand the strategy pattern we use for auth.
- You can write a custom auth strategy in 5 lines.
- You can layer config (defaults → YAML → env → secrets) the right way.

Reading time: ~30 min. Hands-on: ~90 min.

---

## 1. The auth strategy contract

A strategy is just a class with one method:

```python
class AuthStrategy(Protocol):
    def apply(self, headers: dict[str, str]) -> dict[str, str]: ...
```

That's the whole contract. The HTTP client calls `auth.apply(headers)` once
per request before sending. Concrete strategies:

| Strategy | Header it sets | When to use |
|----------|---------------|-------------|
| `BasicAuth(user, pw)` | `Authorization: Basic <b64>` | Legacy / internal endpoints |
| `ApiKeyAuth(key)` | `X-API-Key: <key>` (configurable) | Public APIs with static keys |
| `BearerAuth(jwt)` | `Authorization: Bearer <jwt>` | When you already have the token |
| `OAuth2Auth(...)` | `Authorization: Bearer <auto-fetched>` | OAuth flows; auto-refresh |
| `NoAuth()` | (no-op) | Open endpoints; explicit-anon tests |

Custom strategy in 5 lines (see `examples/05_auth/test_auth_strategies.py`):

```python
class HmacAuth:
    def __init__(self, secret: str) -> None:
        self._secret = secret
    def apply(self, headers: dict[str, str]) -> dict[str, str]:
        ts = str(int(time.time()))
        sig = hmac.new(self._secret.encode(), ts.encode(), "sha256").hexdigest()
        headers["X-Timestamp"] = ts
        headers["X-Signature"] = sig
        return headers
```

That's it. Pass it to any `ApiClient(auth=...)`.

---

## 2. OAuth2 token caching

`OAuth2Auth` is the most interesting strategy because it has *state*:

```
first call:  cache miss → POST to /oauth/token → cache {token, expires_at}
                          ↓
                          set Authorization: Bearer <token>

later call:  cache hit + not near expiry → reuse cached token (no network)
later call:  cache hit + within 30s of expiry → refresh and reuse
```

Read `src/framework/auth/oauth2.py`. Note:
- `_lock` makes it safe across `pytest-xdist` worker threads.
- `leeway_seconds=30` refreshes early so requests don't hit just-expired tokens.
- `invalidate()` exists for explicit-negative tests ("what happens with a stale token?").

**Common pitfall:** scoping `OAuth2Auth` per-test forces a new token-fetch
every test. Always session-scope it — see `tests/conftest.py`.

---

## 3. Layered configuration with Pydantic Settings

Three tiers, highest priority wins:
1. **OS env / `.env`** (highest) — secrets, per-developer overrides.
2. **`environments/<APP_ENV>.yaml`** — per-environment defaults committed to git.
3. **Python defaults on the `Settings` class** (lowest) — sane fallbacks.

Set `APP_ENV=staging` in CI → `staging.yaml` is loaded, env vars override
specific values, secrets come from CI's secret store.

Read `src/framework/config/settings.py` — the `load()` method does the
two-step resolution (bootstrap to find the env, then re-init with YAML
defaults underneath env vars).

### Why not just `os.environ["X"]` everywhere?

- No type coercion (`API_TIMEOUT="10"` is a string, not a float).
- No validation (typos like `API_TIMOUT=10` silently get the default).
- Scattered across the codebase — no single source of truth.

Pydantic Settings gives you all three for free.

---

## 4. Secret hygiene

- `SecretStr` masks values in `repr()` so they never accidentally land in logs.
  Use `.get_secret_value()` only at the moment of HTTP send.
- `.env` is `.gitignore`d; `.env.example` is committed.
- The framework's Allure attacher redacts `Authorization`, `Cookie`, and
  `X-API-Key` before writing them to the report.
- CI gets secrets from GitHub Actions Secrets / Jenkins Credentials, never
  from a `.env` baked into the image.

**Java parallel:** Spring's `@Value("${db.password}")` + `application.yml` +
profiles. Same idea, different syntax.

---

## 5. Per-environment behavior

`environments/dev.yaml`:
```yaml
api_base_url: "http://localhost:8000"
verify_ssl: false                # local SUT has no real cert
log_level: "DEBUG"
log_json: false                  # pretty Rich output for humans
```

`environments/prod.yaml`:
```yaml
api_base_url: "https://api.example.com"
verify_ssl: true
log_level: "WARNING"
log_json: true                   # JSON for log aggregators
```

Switch env on a single CLI run:
```bash
APP_ENV=staging pytest tests/api/ -m smoke
```

---

## 6. Hands-on exercises

1. Add an `HmacAuth` strategy implementing the 5-line snippet above. Wire it
   into a new test against `/secure/api-key` (won't pass, but proves the
   strategy slot works).
2. Add `OAUTH_TOKEN_URL=http://invalid.example/token` to `.env` temporarily
   and run any auth test. Notice the typed timeout error. Revert.
3. Set `APP_ENV=prod` and run `pytest -m smoke`. Watch the pre-flight check
   fail because the SUT isn't at `api.example.com`. This is the framework
   protecting you from running prod tests against the wrong target.

---

## 7. End-of-day checklist

- [ ] You can write a custom auth strategy without consulting the docs.
- [ ] You explained the config resolution order to yourself.
- [ ] You understand why `OAuth2Auth` is session-scoped, not function-scoped.
- [ ] You know which fields are redacted in Allure attachments.

**Tomorrow:** factories, mocks, and how to write meaningful negative tests.
