# Day 7 — Reporting, CI, parallelism, shipping

The integration day. By tonight you should have a green CI run, a published
Allure report, and the muscle memory to ship this framework to your team.

---

## 1. Reporting — Allure first, pytest-html second

We emit both, automatically (configured in `pyproject.toml`):

```toml
addopts = [
    "--alluredir=build/allure-results",
    "--html=build/report.html",
    "--self-contained-html",
]
```

### pytest-html

A single self-contained `report.html` you can email or upload as a CI
artifact. Good for a quick "what happened in this run" view.

### Allure

The richer tool — collects history, supports steps, attachments,
categorization (epic/feature/story), screenshots, retries timeline.

Generate + open locally:
```bash
make report
# requires the allure CLI installed (brew install allure / scoop install allure)
```

In CI, we upload `build/allure-results/` as an artifact and use
`simple-elf/allure-report-action` to render the HTML.

### What the framework attaches automatically

For every request:
- The full URL, method, headers (with secrets redacted), and body.
- The response status, headers, body, and elapsed time.
- The active correlation ID.

Click any failed test in Allure → see the exact request that failed → grep
the server logs for the same correlation ID. This is the workflow that
saves you hours.

### Steps via `api_step`

Group multi-call tests for readability:

```python
from framework.reporting import api_step

with api_step("Create user"):
    user_id = client.post("/users", json_body=payload).json()["id"]

with api_step("Verify user persisted"):
    fetched = client.get(f"/users/{user_id}").json()
```

Allure renders these as collapsible sections under the test.

---

## 2. Parallelism — `pytest-xdist`

```bash
pytest -n auto         # use all CPU cores
pytest -n 4            # exactly 4 workers
pytest -n auto --dist=loadscope     # group tests by class to share fixtures
```

### What "shared" fixtures means under xdist

xdist forks N worker processes. **Each worker runs its own session.** That
means:

- `scope="session"` fixtures run once *per worker*, not once globally.
- Worker-shared resources (a token, a cached value) are independently created
  per worker — fine.
- A test that mutates global state on one worker is invisible to tests on
  another worker. This is why we prefer order-independent tests.

For our framework: the OAuth token gets minted once per worker per session.
Acceptable cost.

### Flake retries

```bash
pytest --reruns 2 --reruns-delay 1
```

**When to use:** integration tests against a flaky network or shared QA env.

**When NOT to use:** local unit-y tests. Retries hide real bugs. Treat any
retry-saved test as a flake to triage, not a victory.

We turn on `--reruns 1` in CI as a safety net but never higher in local runs.

---

## 3. CI walkthrough — `.github/workflows/tests.yml`

```yaml
jobs:
  static-checks:    ← ruff + mypy
  test:             ← matrix Python 3.12/3.13, starts SUT, runs pytest
  publish-allure:   ← downloads results artifact, renders + uploads HTML
```

Key practices baked in:
- **`concurrency: cancel-in-progress`** — rapid pushes don't stack runs.
- **uv cache via `actions/setup-uv`** — installs in seconds.
- **`fail-fast: false`** on the matrix — see all Python versions, not just
  the first to fail.
- **SUT started in background, polled until /health is 200** — no flaky
  "race the boot" failures.
- **Artifacts uploaded `if: always()`** — green or red, you can inspect.

### Jenkins parity — `Jenkinsfile`

Same shape, declarative pipeline, secrets bound from the Jenkins
credentials store. Read it side-by-side with the GH Actions workflow; the
mental model is identical.

---

## 4. Choosing the right marker for the right runtime

| Marker | Where it runs | What it covers |
|--------|---------------|----------------|
| `smoke` | Every PR | Critical path, < 30s |
| `regression` | Every PR (parallel) | Functional coverage, < 5min |
| `slow` | Nightly only | Heavy/long tests |
| `contract` | Nightly only | Pact verification |
| `negative` | Always (bundled with regression) | Failure-mode coverage |

This split keeps PR feedback fast (a developer waits ~5 min, not 45) while
still enforcing full coverage daily.

---

## 5. Shipping checklist for adopting in your team

- [ ] Replace `sut/` with a thin healthcheck against your real staging API.
- [ ] Update `environments/staging.yaml` and `prod.yaml` with your URLs.
- [ ] Set CI secrets: `API_PASSWORD`, `API_KEY`, `OAUTH_CLIENT_SECRET`.
- [ ] Wire Allure publishing to your reporting host (S3 / GitHub Pages /
      Jenkins Allure plugin / Allure TestOps).
- [ ] Decide your marker policy and document it in your team README.
- [ ] Set a coverage floor (`fail_under` in `pyproject.toml`) you actually
      believe in. Default 70 is a starting point.
- [ ] Decide retry policy: we ship `--reruns 1` in CI; raise/lower based on
      your env's stability.

---

## 6. End-of-week checklist

- [ ] Local: `make test` is green.
- [ ] CI: a push to a feature branch produces a green run with artifacts.
- [ ] You can navigate the Allure report and locate request/response payloads.
- [ ] You added one new test on your own without referring back to docs.
- [ ] You can explain to a colleague why we chose pytest over Robot
      Framework, why Pydantic over manual dict validation, why uv over pip.

You're ready to maintain and extend this framework on your real project.

---

## What to do after Week 1

- **Week 2:** add tests against your actual production API. Replace `sut/`
  with a stub healthcheck.
- **Week 3:** turn on Pact verification for one consumer/provider pair.
- **Month 2:** add Locust to your nightly CI; set p95 SLO assertions.
- **Ongoing:** read `docs/best_practices.md` quarterly. Code review your
  test PRs against `docs/pitfalls.md`.

Welcome to Python test automation.
