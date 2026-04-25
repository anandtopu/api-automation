# Troubleshooting

Recipes for the failures you'll actually hit.

---

## 1. `make install` fails

**`uv: command not found`**
- Install uv. See `docs/01_setup_and_first_test.md` §1.
- Ensure `~/.local/bin` (Linux/macOS) or `%USERPROFILE%\.local\bin`
  (Windows) is on `PATH`.

**`failed to read pyproject.toml`**
- Run from the repo root, not a subdirectory.

**`pre-commit: command not found`** (warning, not fatal)
- The `make install` target tolerates this. Install pre-commit later with
  `uv run pre-commit install`.

---

## 2. Tests can't reach the SUT

**Symptom:** `pytest.exit: SUT at localhost:8000 is not reachable`

This is the `_sut_must_be_up` fixture failing-fast. Causes:
- SUT is not running. Start it: `make sut-up` (or `make sut-docker`).
- SUT crashed. Check the terminal where you ran `make sut-up`.
- Wrong port. Check `API_BASE_URL` in `.env`.
- Container network issue (Docker on Mac/Windows). Try `127.0.0.1` instead of `localhost`.

Quick check:
```bash
curl -v http://localhost:8000/health
```

---

## 3. ImportError: cannot import name 'framework'

**Cause:** Python isn't picking up `src/` as a source root.

**Fix:** make sure you ran via `uv run` (Makefile does this) or that you
have `src/` on `PYTHONPATH`. The `[tool.pytest.ini_options].pythonpath`
setting in `pyproject.toml` handles this for pytest.

If running ad-hoc Python from the repo:
```bash
PYTHONPATH=src python my_script.py
```

---

## 4. Pydantic ValidationError on a known-good API response

**Symptom:** Server returns 200 with a sensible body but `User.model_validate(...)`
raises with `extra fields not permitted`.

**Cause:** the SUT added a field. We use `extra="forbid"` in test models —
that's by design; it surfaces drift.

**Fix options:**
- Update the model to include the new field.
- Switch the model's `model_config` to `extra="ignore"` if you don't care.

The first option is correct for production frameworks; the second is a
short-term workaround.

---

## 5. `pytest -n auto` fails differently than `pytest`

xdist runs tests in separate worker processes. Common causes:

- A session-scoped fixture you assumed was global is actually
  per-worker — you may be racing on a shared external resource.
- Tests are order-dependent and the random sharding exposed it. Fix the
  tests (don't pin the seed).
- Logging from multiple workers interleaves on stdout. Add `-s` only on the
  worker that's interesting; or set `LOG_JSON=true` and grep by
  correlation ID.

---

## 6. `responses` mock isn't intercepting

**Symptom:** test makes a real network call instead of using the stub.

Causes:
- Forgot the `@responses.activate` decorator (or the `responses.RequestsMock()`
  context manager).
- The code under test is using `httpx`, not `requests`. Use `respx` instead.
- The URL passed to `responses.get(...)` doesn't match the URL the code
  actually requests. Add `print(responses.calls)` to see what was sent.

---

## 7. OAuth2 token-fetch loops every test

**Cause:** `OAuth2Auth` is function-scoped instead of session-scoped, OR
`oauth2_auth.invalidate()` is being called somewhere.

**Fix:** session-scope the strategy in `tests/conftest.py` (already done).
Audit any `invalidate()` calls.

---

## 8. Allure report empty / missing tests

- Did `pytest` actually write to `build/allure-results/`? Check the directory
  exists and contains `.json` files.
- Are you generating from the *right* directory? `allure generate
  build/allure-results -o build/allure-report --clean`.
- Browser caching? Hard-refresh (`Ctrl+Shift+R`) the report.

---

## 9. Hooks (pre-commit) run forever

- The first run downloads hook environments — slow. Subsequent runs are fast.
- If stuck, run with `pre-commit run --all-files -v` to see what's hanging.
- To bypass for an emergency commit: `git commit --no-verify` (don't make
  it a habit).

---

## 10. `EmailStr` import error

**Cause:** Pydantic v2 needs the `email-validator` extra.

**Fix:** Already in our deps under `pydantic` — re-run `uv sync --all-extras`.
If you've forked deps, ensure `pydantic[email]` (or `email-validator`) is
present.

---

## 11. Async test never completes

Common gotchas:
- Forgot to `await` something — coroutine sits unrun. Set
  `PYTHONASYNCIODEBUG=1` to surface it.
- Reused an `httpx.AsyncClient` across event loops. The `async_client`
  fixture is function-scoped for this reason; respect that.
- `asyncio.gather(...)` with a hanging task — wrap with `asyncio.wait_for(...,
  timeout=...)`.

---

## 12. CI passes, local fails (or vice versa)

Top causes (in order of likelihood):
1. Different `.env` values. CI sets explicit env vars; local picks up
   `.env`. Diff your `.env` against `.github/workflows/tests.yml`.
2. Network differences (corporate proxy locally; clean network in CI).
3. Time zone (`freezegun` / `time.time()`). Pin `TZ=UTC` if needed.
4. Different Python version. CI runs the matrix; you may be on 3.12 and CI
   3.13. Run `uv python install 3.13 && uv venv --python 3.13` to match.

---

## 13. "I broke `pyproject.toml`"

```bash
git checkout pyproject.toml uv.lock
uv sync --all-extras
```

Then redo your changes more carefully. `uv lock` regenerates the lockfile;
`uv sync` materializes it.

---

## When all else fails

- Clean rebuild: `make clean && rm -rf .venv uv.lock && make install`.
- Inspect the framework: it's deliberately small. Add a `breakpoint()`
  in `framework/clients/api_client.py::_send_once` to see exactly what's
  going over the wire.
- Open the Allure attachment for a failed test — request and response
  payloads are dumped there with secrets redacted.
