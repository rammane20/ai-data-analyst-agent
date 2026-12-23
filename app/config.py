"""Application configuration.

All settings come from environment variables (or a local ``.env`` file),
so the same code runs locally, with Docker MongoDB auth, or on MongoDB Atlas
without code changes.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from functools import lru_cache

try:  # optional until python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

logger = logging.getLogger(__name__)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid integer for %s=%r; using default %d", name, raw, default)
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _env_csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    return items or default


@dataclass
class Settings:
    """Runtime settings for the agent, the database, safety limits, and the API."""

    # LLM provider: "mock" (offline, deterministic), "openai" (Gemini / Ollama / OpenAI), or "anthropic"
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "mock").strip().lower())
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", "").strip())
    anthropic_model: str = field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5").strip())
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip())
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip())
    # OpenAI-compatible base URL: works for both Google Gemini and local Ollama
    openai_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", "").strip())

    # Database:
    #   mongodb_uri      -> READ-ONLY app user (`read` role only)
    #   mongodb_seed_uri -> admin/write user used ONLY by app/db/seed.py
    mongodb_uri: str = field(default_factory=lambda: os.getenv("MONGODB_URI", "").strip())
    mongodb_seed_uri: str = field(default_factory=lambda: os.getenv("MONGODB_SEED_URI", "").strip())
    mongodb_db: str = field(default_factory=lambda: os.getenv("MONGODB_DB", "ai_analyst").strip())
    allowed_collections: tuple[str, ...] = field(
        default_factory=lambda: _env_csv("ALLOWED_COLLECTIONS", ("customers", "products", "orders"))
    )

    # Optional MongoDB Model API (Voyage AI embeddings)
    mongodb_model_api_key: str = field(default_factory=lambda: os.getenv("MONGODB_MODEL_API_KEY", "").strip())
    mongodb_model_endpoint: str = field(
        default_factory=lambda: os.getenv("MONGODB_MODEL_ENDPOINT", "https://ai.mongodb.com/v1").strip()
    )
    voyage_model: str = field(default_factory=lambda: os.getenv("VOYAGE_MODEL", "voyage-3.5-lite").strip())

    # Agent & safety limits
    mock_chaos: bool = field(default_factory=lambda: _env_bool("MOCK_CHAOS", False))
    max_retries: int = field(default_factory=lambda: _env_int("MAX_RETRIES", 1))
    max_agent_steps: int = field(default_factory=lambda: _env_int("MAX_AGENT_STEPS", 8))
    max_pipeline_stages: int = field(default_factory=lambda: _env_int("MAX_PIPELINE_STAGES", 10))
    max_result_docs: int = field(default_factory=lambda: _env_int("MAX_RESULT_DOCS", 100))
    max_time_ms: int = field(default_factory=lambda: _env_int("MAX_TIME_MS", 5000))

    # Logging & API
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").strip().upper())
    cors_origins: list[str] = field(
        default_factory=lambda: list(
            _env_csv("CORS_ORIGINS", ("http://localhost:8501", "http://localhost:3000"))
        )
    )

    def __post_init__(self) -> None:
        if self.max_retries < 0:
            raise ValueError("MAX_RETRIES must be >= 0")
        if self.max_pipeline_stages < 1:
            raise ValueError("MAX_PIPELINE_STAGES must be >= 1")
        if self.max_result_docs < 1:
            raise ValueError("MAX_RESULT_DOCS must be >= 1")
        if self.max_time_ms < 100:
            raise ValueError("MAX_TIME_MS must be >= 100")

    @property
    def has_live_llm(self) -> bool:
        """True only when a real (non-mock) provider is selected with a key set."""
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        if self.llm_provider == "openai":
            return bool(self.openai_api_key)
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
