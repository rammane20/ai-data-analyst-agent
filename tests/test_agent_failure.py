"""Agent edge-case tests: provider failures, bad JSON, retry-once, empty results, DB down."""
from __future__ import annotations

import pytest

from app.agent import orchestrator
from app.agent.llm import LLMAction
from app.agent.orchestrator import run_agent
from app.config import Settings
from app.db.mongo import DatabaseUnavailableError, create_database


class _StubCol:
    def __init__(self, rows):
        self._rows = rows

    def aggregate(self, pipeline, maxTimeMS=None):
        return list(self._rows)

    def count_documents(self, q):
        return len(self._rows)


class _StubDB:
    def __init__(self, rows):
        self._rows = rows

    def __getitem__(self, name):
        return _StubCol(self._rows)

    def list_collection_names(self):
        return ["orders"]


class _StubBackend:
    mode = "stub"

    def __init__(self, rows=None):
        self.db = _StubDB(rows if rows is not None else [{"_id": "Pune", "orders": 5}])

    def collection_counts(self):
        return {"orders": len(self.db._rows)}


def test_provider_init_failure_is_structured(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_get_provider(settings):
        raise ValueError("OPENAI_API_KEY is not set")

    monkeypatch.setattr(orchestrator, "get_provider", broken_get_provider)
    result = run_agent(_StubBackend(), "What was total revenue in 2026?", Settings(llm_provider="openai"))
    assert result.success is False
    assert "planner is unavailable" in result.answer
    assert "OPENAI_API_KEY" in result.answer
    assert result.provider == "openai"
    assert result.duration_ms >= 0


def test_provider_api_failure_is_structured(monkeypatch: pytest.MonkeyPatch) -> None:
    class ExplodingProvider:
        provider_name = "openai"

        def start(self, question, tool_specs):
            raise RuntimeError("HTTP 400: User location is not supported for the API use.")

    monkeypatch.setattr(orchestrator, "get_provider", lambda settings: ExplodingProvider())
    result = run_agent(_StubBackend(), "Total revenue?", Settings(llm_provider="openai"))
    assert result.success is False
    assert "not supported" in result.answer


def test_bad_json_retries_once_and_recovers(monkeypatch: pytest.MonkeyPatch) -> None:
    class BadJsonThenValid:
        provider_name = "stub"

        def __init__(self):
            self.seen_error = ""

        def start(self, question, tool_specs):
            return LLMAction(
                "tool",
                tool_name="run_aggregation",
                tool_args={},
                parse_error="Invalid JSON arguments for tool 'run_aggregation': Expecting value",
            )

        def observe(self, feedback):
            if not feedback.get("ok"):
                self.seen_error = feedback.get("error", "")
                return LLMAction(
                    "tool",
                    tool_name="run_aggregation",
                    tool_args={
                        "collection": "orders",
                        "pipeline": [{"$group": {"_id": "$city", "orders": {"$sum": 1}}}],
                    },
                )
            return LLMAction("final", text="Pune has 5 orders.")

    provider = BadJsonThenValid()
    monkeypatch.setattr(orchestrator, "get_provider", lambda settings: provider)
    result = run_agent(_StubBackend(), "Orders by city?", Settings(max_retries=1))
    assert result.success is True
    assert "Invalid JSON" in provider.seen_error
    assert result.retries == 1
    assert result.collection_used == "orders"
    assert result.pipeline_used is not None and result.pipeline_used[-1] == {"$limit": 100}


def test_retry_once_stops_after_second_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class AlwaysUnsafe:
        provider_name = "stub"

        def start(self, question, tool_specs):
            return LLMAction("tool", tool_name="run_aggregation", tool_args={"collection": "orders", "pipeline": [{"$out": "x"}]})

        def observe(self, feedback):
            return LLMAction("tool", tool_name="run_aggregation", tool_args={"collection": "orders", "pipeline": [{"$where": "1==1"}]})

    monkeypatch.setattr(orchestrator, "get_provider", lambda settings: AlwaysUnsafe())
    result = run_agent(_StubBackend(), "Drop stuff?", Settings(max_retries=1))
    assert result.success is False
    assert result.retries == 1
    assert result.malformed_blocked == 2
    assert "after 1 retry" in result.answer


def test_empty_results_handled_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    class EmptyQueryProvider:
        provider_name = "stub"

        def start(self, question, tool_specs):
            return LLMAction(
                "tool",
                tool_name="run_aggregation",
                tool_args={"collection": "orders", "pipeline": [{"$match": {"status": "nonexistent"}}]},
            )

        def observe(self, feedback):
            assert feedback["ok"] is True and feedback["rows"] == []
            return LLMAction("final", text="No matching orders were found.")

    monkeypatch.setattr(orchestrator, "get_provider", lambda settings: EmptyQueryProvider())
    result = run_agent(_StubBackend(rows=[]), "Orders with nonexistent status?", Settings(max_retries=1))
    assert result.success is True
    assert result.table == []
    assert result.pipeline_used is not None
    assert "No matching orders" in result.answer


def test_database_unavailable_returns_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class DBDownProvider:
        provider_name = "stub"

        def start(self, question, tool_specs):
            raise DatabaseUnavailableError("Cannot connect to MongoDB at mongodb://***:***@127.0.0.1:27017/ai_analyst")

    monkeypatch.setattr(orchestrator, "get_provider", lambda settings: DBDownProvider())
    result = run_agent(_StubBackend(), "Total revenue?", Settings(llm_provider="openai"))
    assert result.success is False
    assert "database is unavailable" in result.answer.lower()
    assert "planner is unavailable" not in result.answer.lower()


def test_create_database_does_not_silently_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.db import mongo as mongo_mod

    def fail_connect(uri, db_name, timeout_ms=5000):
        raise DatabaseUnavailableError("Connection refused")

    monkeypatch.setattr(mongo_mod, "MongoBackend", fail_connect)
    settings = Settings(mongodb_uri="mongodb://ro:pw@127.0.0.1:27017/ai_analyst", mongodb_db="ai_analyst")
    with pytest.raises(DatabaseUnavailableError):
        create_database(settings, allow_fallback=False)
