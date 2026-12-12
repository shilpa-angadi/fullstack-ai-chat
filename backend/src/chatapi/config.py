"""Runtime settings, from the environment with offline-friendly defaults."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CHATAPI_", frozen=True)

    # History store. "sqlite:///:memory:" or "sqlite:///path.db" or "postgresql://user:pw@host/db".
    database_url: str = "sqlite:///:memory:"
    # Provider: "echo" is deterministic and keyless; "openai" proxies a real upstream.
    provider: str = "echo"
    openai_base_url: str = "https://api.openai.com/v1"
    # Per-API-key request budget.
    rate_limit_per_minute: int = 30
    # Artificial per-token delay (ms) on the echo provider, so streaming is visible in a demo.
    stream_token_delay_ms: int = 8


def get_settings() -> Settings:
    return Settings()
