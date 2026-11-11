from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo-root `.env` (copied from `.env.example`, see docs/system-manual.md).
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Runtime configuration read from environment / `.env` (see docs/system-manual.md)."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen3:8b"
    llm_api_key: str = "ollama"
    llm_timeout_s: float = 120
    # Ollama ignores qwen3's `/no_think`; "none" switches thinking off (~25 s → <1 s).
    # Empty = do not send the parameter (endpoints that reject it).
    llm_reasoning_effort: str = "none"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
