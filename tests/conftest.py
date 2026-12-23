"""Shared fixtures: seeded demo DB + TestClient with the demo backend wired in."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.db.mongo import DemoBackend


@pytest.fixture
def demo_db() -> DemoBackend:
    """Fresh in-memory MongoDB with the seeded sample dataset (seeds on init)."""
    return DemoBackend(seed=42)


@pytest.fixture
def settings() -> Settings:
    return Settings(llm_provider="mock", mongodb_uri="", mock_chaos=False)


@pytest.fixture
def client(demo_db: DemoBackend, monkeypatch: pytest.MonkeyPatch):
    """API tests always run with the mock planner, regardless of a local .env."""
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    from app.main import app, get_db_dep

    app.dependency_overrides[get_db_dep] = lambda: demo_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    get_settings.cache_clear()
