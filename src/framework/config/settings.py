"""Typed configuration loader.

Resolution order (highest priority first):
  1. OS environment variables / `.env` file
  2. `src/framework/config/environments/<APP_ENV>.yaml`
  3. The defaults declared on the Settings class

This means a developer can override any value just by setting an env var,
without touching YAML — friendly to CI secrets and to per-developer setups.

The Java analogue is roughly Spring's `application-<profile>.yml` + env vars.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import Field, HttpUrl, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_DIR = Path(__file__).parent / "environments"


def _load_yaml_for_env(env: str) -> dict[str, Any]:
    """Load `<env>.yaml` if it exists; return {} otherwise. Missing keys are fine."""
    candidate = _ENV_DIR / f"{env}.yaml"
    if not candidate.exists():
        return {}
    with candidate.open() as fh:
        loaded = yaml.safe_load(fh) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"{candidate} must be a YAML mapping at top level")
    return loaded


class Settings(BaseSettings):
    """All test-framework configuration in one strongly-typed place."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",  # match .env names verbatim
        case_sensitive=False,
        extra="ignore",
    )

    # ── meta ──
    app_env: Literal["dev", "staging", "prod"] = Field(default="dev", alias="APP_ENV")

    # ── HTTP ──
    api_base_url: HttpUrl = Field(default=HttpUrl("http://localhost:8000"), alias="API_BASE_URL")
    api_timeout: float = Field(default=10.0, alias="API_TIMEOUT", ge=0.1, le=300.0)
    verify_ssl: bool = Field(default=True, alias="VERIFY_SSL")
    max_retries: int = Field(default=3, alias="MAX_RETRIES", ge=0, le=10)
    retry_backoff_seconds: float = Field(default=0.5, alias="RETRY_BACKOFF", ge=0)

    # ── Auth ──
    api_username: str = Field(default="admin", alias="API_USERNAME")
    api_password: SecretStr = Field(default=SecretStr("changeme"), alias="API_PASSWORD")
    api_key: SecretStr = Field(default=SecretStr("local-dev-key"), alias="API_KEY")
    oauth_client_id: str = Field(default="local-client", alias="OAUTH_CLIENT_ID")
    oauth_client_secret: SecretStr = Field(
        default=SecretStr("local-secret"), alias="OAUTH_CLIENT_SECRET"
    )
    oauth_token_url: HttpUrl = Field(
        default=HttpUrl("http://localhost:8000/oauth/token"), alias="OAUTH_TOKEN_URL"
    )

    # ── Logging ──
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", alias="LOG_LEVEL"
    )
    log_json: bool = Field(default=False, alias="LOG_JSON")

    @field_validator("api_base_url", "oauth_token_url")
    @classmethod
    def _strip_trailing_slash(cls, v: HttpUrl) -> HttpUrl:
        # Avoid double-slashes when we concatenate paths in clients.
        as_str = str(v).rstrip("/")
        return HttpUrl(as_str)

    @classmethod
    def load(cls) -> Settings:
        """Build a Settings by merging env-file-vars over the right YAML profile."""
        # Step 1: figure out the active profile from OS env / .env (no YAML yet).
        bootstrap = cls()
        # Step 2: layer YAML defaults underneath, then re-init so env vars still win.
        yaml_defaults = _load_yaml_for_env(bootstrap.app_env)
        return cls(**yaml_defaults)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached accessor — call this from anywhere; the load happens once per process."""
    return Settings.load()


# Convenience singleton — fine for tests, which never need to reload settings.
settings = get_settings()
