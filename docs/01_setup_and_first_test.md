# Day 1 — Setup and your first test

## Goal

End the day with:
- `uv` installed
- The repo set up
- The local SUT (System Under Test) running
- The smoke test passing locally

Reading time: ~30 min. Hands-on: ~90 min.

---

## 1. Install uv

`uv` is a Rust-implemented Python package manager — replaces `pip` + `venv` +
`pip-tools` + `pyenv`. ~10–100× faster than pip. Maintained by Astral (same
team as ruff).

**Why we chose uv over Poetry/pip:**
- One tool for Python install, venv, lock, sync.
- The lockfile (`uv.lock`) is fast and deterministic.
- Drop-in `pip` interface for legacy workflows (`uv pip install ...`).

Install (Windows PowerShell):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Install (macOS / Linux / WSL):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Verify:
```bash
uv --version          # → uv 0.x.x
```

---

## 2. Clone and bootstrap the repo

```bash
cd <wherever>
# already cloned in your case — just cd into the project root
make install         # uv sync --all-extras  +  pre-commit install
```

What `make install` did:
1. `uv sync --all-extras` — created `.venv/`, installed every dependency
   (framework + SUT + perf + dev) from `uv.lock`.
2. `pre-commit install` — registered the git hook so commits are auto-linted.

**Java parallel:**
| What `uv sync` does | Maven/Gradle equivalent |
|---|---|
| Reads `pyproject.toml` for declared deps | Reads `pom.xml` / `build.gradle` |
| Locks transitive deps in `uv.lock` | Maven's effective POM / Gradle lockfile |
| Materializes them into `.venv/` | `~/.m2/repository` cache |

---

## 3. The repo at a glance

```
src/framework/        ← reusable test framework (the *interesting* code)
sut/                  ← FastAPI app the tests point at (the "system under test")
tests/                ← real tests using the framework against the SUT
examples/             ← progressive learning examples (lessons 01 → 07)
docs/                 ← this curriculum
.github/workflows/    ← GitHub Actions CI
Jenkinsfile           ← Jenkins pipeline (mirror of GH Actions)
pyproject.toml        ← project metadata + tool config (pytest, ruff, mypy)
Makefile              ← common commands (install, test, lint, sut-up, ...)
```

The high-impact directories are `src/framework/` (study this), `tests/` (copy
patterns from this), and `docs/` (read this).

---

## 4. Start the SUT and run the smoke test

Two terminals:

**Terminal 1 — start the SUT:**
```bash
make sut-up
# → uvicorn running on http://localhost:8000
# Hit Ctrl-C to stop. The --reload flag means file changes restart it.
```

Sanity check the SUT manually (in a third terminal or browser):
```bash
curl http://localhost:8000/health
# {"status": "ok"}
```

**Terminal 2 — run the smoke test:**
```bash
make smoke
# → pytest -m smoke
# → 3 passed in 1.4s
```

If you see green, you're done with Day 1. If anything failed, jump to
`docs/troubleshooting.md`.

---

## 5. What just happened — request lifecycle

The smoke test that just ran (`tests/api/test_health.py`) executed roughly
this path:

```
pytest                              ← discovers test_health_returns_ok
  └── conftest fixtures
        ├── _sut_must_be_up         ← session-scoped pre-flight
        ├── _correlation_id         ← per-test X-Correlation-Id
        └── anon_client             ← framework.clients.ApiClient()
              └── ApiClient.get("/health")
                    ├── auth.apply(headers)        ← NoAuth → no-op
                    ├── tenacity wrapper           ← retries on 5xx/network
                    ├── requests.Session.request   ← actual HTTP call
                    ├── allure attach req+resp     ← reporting
                    └── return ApiResponse         ← framework wrapper
        └── assert_status(response, 200)
```

Skim `src/framework/clients/api_client.py` to see this in code. Don't try
to memorize it — just notice the layering.

---

## 6. End-of-day checklist

- [ ] `uv --version` works
- [ ] `make install` finished without errors
- [ ] `make sut-up` serves http://localhost:8000/health
- [ ] `make smoke` passes
- [ ] You skimmed `src/framework/clients/api_client.py`

**Tomorrow:** pytest fixtures, scopes, parametrize — the parts that look most
different from JUnit/TestNG.
