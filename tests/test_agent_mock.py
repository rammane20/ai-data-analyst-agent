"""Agent-loop tests using the deterministic mock planner + demo database."""
from __future__ import annotations

from app.agent.llm import MockLLM, detect_intent, get_provider
from app.agent.orchestrator import run_agent
from app.config import Settings


def test_simple_revenue_question(settings: Settings, demo_db):
    result = run_agent(demo_db, "What was our total completed revenue in 2026?", settings)
    assert result.success
    assert result.table and len(result.table) == 1
    assert result.table[0].get("total_revenue", 0) > 0
    tools_used = [s.tool for s in result.steps]
    assert tools_used[0] == "list_collections"
    assert "inspect_schema" in tools_used
    assert "run_aggregation" in tools_used
    assert "₹" in result.answer


def test_multi_row_question_returns_chart(settings: Settings, demo_db):
    result = run_agent(demo_db, "Show revenue by category", settings)
    assert result.success
    assert result.chart is not None
    assert result.chart.type == "bar"
    assert len(result.chart.labels) == len(result.chart.values)
    assert len(result.chart.labels) >= 5
    # revenue must be sorted descending by the pipeline
    values = result.chart.values
    assert values == sorted(values, reverse=True)


def test_customer_segment_question_hits_customers_collection(settings: Settings, demo_db):
    result = run_agent(demo_db, "How many customers do we have in each segment?", settings)
    assert result.success
    labels = [row["label"] for row in result.table]
    assert set(labels) == {"Consumer", "Corporate", "SMB"}
    agg_collections = {s.args.get("collection") for s in result.steps if s.tool == "run_aggregation"}
    assert agg_collections == {"customers"}


def test_intent_detection():
    assert detect_intent("What was total revenue in 2025?") == "total_revenue"
    assert detect_intent("revenue by category please") == "revenue_by_category"
    assert detect_intent("top 5 products by revenue") == "top_products"
    assert detect_intent("average order value by channel") == "aov_by_channel"
    assert detect_intent("orders per month in 2026") == "orders_by_month"


def test_chaos_mode_self_correction(settings: Settings, demo_db):
    """With fault injection on, every malformed first attempt must be blocked by
    the guard, corrected on retry, and still produce the correct answer."""
    chaos_settings = Settings(**{**settings.__dict__, "mock_chaos": True})
    questions = [
        "What was our total completed revenue in 2026?",
        "Show revenue by category",
        "Which city placed the most orders?",
        "What are the top 5 products by revenue?",
        "How many customers do we have in each segment?",
    ]
    total_blocked = 0
    for question in questions:
        result = run_agent(demo_db, question, chaos_settings)
        assert result.success, f"chaos broke the agent on: {question}"
        assert result.malformed_blocked >= 1, f"guard did not catch injected fault: {question}"
        assert result.table, f"no results after correction: {question}"
        total_blocked += result.malformed_blocked
    assert total_blocked >= len(questions)


def test_clean_mock_has_no_retries(settings: Settings, demo_db):
    result = run_agent(demo_db, "What is the average order value by channel?", settings)
    assert result.success
    assert result.retries == 0
    assert result.malformed_blocked == 0


def test_provider_factory():
    assert get_provider(Settings(llm_provider="mock")).provider_name == "mock"
    planner = MockLLM(Settings(mock_chaos=True), chaos=None)
    assert planner.chaos is True  # falls back to settings when chaos=None
