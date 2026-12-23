"""Tests for the MongoDB Model API (Voyage) embedding client - hermetic.

No network is touched: requests.post is monkeypatched. A live smoke test
can be run manually with RUN_LIVE_EMBEDDING=1 when MONGODB_MODEL_API_KEY is set.
"""
from __future__ import annotations

import os
from unittest.mock import MagicMock

import pytest

from app.config import Settings
from app.db.embeddings import VoyageEmbedder


def _fake_response(status_code: int = 200, n_vectors: int = 2, dim: int = 4) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = {
        "object": "list",
        "model": "voyage-3.5-lite",
        "data": [{"object": "embedding", "index": i, "embedding": [0.1 * (i + 1)] * dim}
                 for i in range(n_vectors)],
    }
    response.text = "ok" if status_code == 200 else "boom"
    return response


def test_embed_maps_vectors_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    posted = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        posted.update(url=url, headers=headers, json=json, timeout=timeout)
        return _fake_response()

    monkeypatch.setattr("app.db.embeddings.requests.post", fake_post)
    settings = Settings(mongodb_model_api_key="al-test", mongodb_model_endpoint="https://ai.mongodb.com")
    vectors = VoyageEmbedder(settings).embed(["alpha", "beta"])

    assert len(vectors) == 2 and vectors[1] == [0.2] * 4
    assert posted["url"] == "https://ai.mongodb.com/embeddings"
    assert posted["headers"]["Authorization"] == "Bearer al-test"
    assert posted["json"]["model"] == "voyage-3.5-lite"
    assert posted["json"]["input_type"] == "document"


def test_embed_query_type_is_forwarded(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen["json"] = json
        return _fake_response(n_vectors=1)

    monkeypatch.setattr("app.db.embeddings.requests.post", fake_post)
    settings = Settings(mongodb_model_api_key="al-test")
    VoyageEmbedder(settings).embed_one("which city leads?", input_type="query")
    assert seen["json"]["input_type"] == "query"


def test_missing_key_raises_informative_error() -> None:
    with pytest.raises(RuntimeError, match="MONGODB_MODEL_API_KEY"):
        VoyageEmbedder(Settings(mongodb_model_api_key="")).embed(["x"])


def test_http_error_and_count_mismatch_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.db.embeddings.requests.post", lambda *a, **k: _fake_response(status_code=401))
    settings = Settings(mongodb_model_api_key="al-test")
    with pytest.raises(RuntimeError, match="HTTP 401"):
        VoyageEmbedder(settings).embed(["x"])

    monkeypatch.setattr("app.db.embeddings.requests.post",
                        lambda *a, **k: _fake_response(n_vectors=1))
    with pytest.raises(RuntimeError, match="1 vectors for 2"):
        VoyageEmbedder(settings).embed(["x", "y"])


@pytest.mark.skipif(not os.environ.get("RUN_LIVE_EMBEDDING"),
                    reason="set RUN_LIVE_EMBEDDING=1 to smoke-test the real endpoint")
def test_live_smoke() -> None:  # pragma: no cover - manual, needs a real key
    vectors = VoyageEmbedder().embed(["total revenue by year"])
    assert len(vectors) == 1 and len(vectors[0]) > 128
