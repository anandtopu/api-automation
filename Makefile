# Common entrypoints. The framework treats `make` like a Maven/Gradle task runner.
# Anything you can do in CI is reachable from here, so onboarding is one command.

PY := uv run
PYTEST := $(PY) pytest

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS=":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

# ── Setup ─────────────────────────────────────────────────────────────
.PHONY: install
install: ## Create venv and install all deps (incl. dev/sut/perf)
	uv sync --all-extras
	$(PY) pre-commit install || true

.PHONY: lock
lock: ## Refresh uv.lock without installing
	uv lock

# ── Quality gates ─────────────────────────────────────────────────────
.PHONY: lint
lint: ## Run ruff check
	$(PY) ruff check .

.PHONY: format
format: ## Auto-format with ruff
	$(PY) ruff format .
	$(PY) ruff check . --fix

.PHONY: typecheck
typecheck: ## Run mypy on framework code
	$(PY) mypy src/framework

.PHONY: check
check: lint typecheck ## All static checks

# ── SUT lifecycle ─────────────────────────────────────────────────────
.PHONY: sut-up
sut-up: ## Start the FastAPI System Under Test in the background
	$(PY) uvicorn sut.main:app --host 0.0.0.0 --port 8000 --reload

.PHONY: sut-docker
sut-docker: ## Start the SUT via docker-compose
	docker compose -f sut/docker-compose.yml up --build -d

.PHONY: sut-docker-down
sut-docker-down:
	docker compose -f sut/docker-compose.yml down -v

# ── Tests ─────────────────────────────────────────────────────────────
.PHONY: test
test: ## Run full suite serially
	$(PYTEST)

.PHONY: smoke
smoke: ## Run smoke subset only
	$(PYTEST) -m smoke

.PHONY: regression
regression: ## Run regression suite in parallel
	$(PYTEST) -m regression -n auto

.PHONY: parallel
parallel: ## Run everything in parallel across CPU cores
	$(PYTEST) -n auto

.PHONY: examples
examples: ## Run only the learning examples
	$(PYTEST) examples/

# ── Reporting ─────────────────────────────────────────────────────────
.PHONY: report
report: ## Generate and open Allure report
	$(PY) allure generate build/allure-results -o build/allure-report --clean
	$(PY) allure open build/allure-report

.PHONY: clean
clean: ## Remove build/test artifacts
	rm -rf build .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov
