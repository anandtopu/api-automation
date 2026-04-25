# Documentation Index

This repo is structured as a **one-week curriculum** for an experienced Java
test-automation engineer learning Python. Read top-to-bottom; each day builds
on the last.

## Daily curriculum

| Day | File | What you'll learn |
|----:|------|-------------------|
|   1 | [01_setup_and_first_test.md](01_setup_and_first_test.md) | Install uv, read the layout, run a test |
|   2 | [02_pytest_fundamentals.md](02_pytest_fundamentals.md) | Fixtures, scopes, markers, parametrize |
|   3 | [03_http_clients_and_models.md](03_http_clients_and_models.md) | ApiClient, Pydantic, JSON Schema |
|   4 | [04_auth_and_config.md](04_auth_and_config.md) | Auth strategies, Pydantic Settings, secrets |
|   5 | [05_factories_mocks_and_negative.md](05_factories_mocks_and_negative.md) | factory_boy, responses/respx, negative tests |
|   6 | [06_async_graphql_contract_perf.md](06_async_graphql_contract_perf.md) | httpx async, GraphQL, Pact, Locust |
|   7 | [07_reporting_ci_and_shipping.md](07_reporting_ci_and_shipping.md) | Allure, GitHub Actions, Jenkins, parallelism |

## Reference (read whenever)

| File | What's in it |
|------|--------------|
| [architecture.md](architecture.md) | High-level diagram, request lifecycle, extension points |
| [decisions.md](decisions.md) | Tool selection — what we picked and why (mini-ADRs) |
| [java_to_python_rosetta.md](java_to_python_rosetta.md) | Side-by-side Java↔Python for every concept |
| [best_practices.md](best_practices.md) | Patterns we follow + why |
| [troubleshooting.md](troubleshooting.md) | "It broke, what now" recipes |
| [pitfalls.md](pitfalls.md) | The mistakes Java devs make in their first month |

## Suggested study load

* **2–3 hours/day** of focused reading + typing along.
* By Day 4 you should be writing your own tests against the SUT without
  copy-pasting.
* Day 7 is where it all comes together: green CI + an Allure report.
