"""LLM providers behind one interface.

All providers speak the same protocol:

* ``start(question, tool_specs) -> LLMAction``   - first decision
* ``observe(feedback) -> LLMAction``            - next decision after a tool result

``LLMAction`` is either ``kind="tool"`` (name + args) or ``kind="final"`` (text).

* :class:`MockLLM` - deterministic offline planner. No API key needed; makes
  the whole project runnable and testable out of the box, and with
  ``MOCK_CHAOS=1`` it *intentionally* emits malformed pipelines so the
  guard + self-correction loop can be demonstrated and benchmarked.
* :class:`AnthropicLLM` / :class:`OpenAILLM` - real function-calling loops
  for live use (install the SDK and set the key; nothing else changes).
"""
from __future__ import annotations

import datetime as _dt
import importlib.util
import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Callable

from app.config import Settings, get_settings
from app.tools.registry import TOOL_SPECS
from app.utils.serialize import format_inr

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an AI data analyst agent answering questions about a MongoDB \
e-commerce database (collections: products, customers, orders).

Rules:
1. Start with list_collections, and always inspect_schema a collection before aggregating it.
2. Only read-only aggregations using allowlisted stages. Never guess field names - use what inspect_schema returned.
3. Never use $out, $merge, $where, $function, or $accumulator. Only use $lookup/$unionWith on allowed collections.
4. Call ONE tool at a time and pass valid JSON arguments.
5. If a tool returns an error (including bad JSON or guard rejection), read the error and hint, fix your call, and retry once.
6. After results, answer concisely in plain English with the key numbers. Format currency \
as INR with Indian digit grouping (e.g. ₹12,34,567).
7. If results are categorical (categories, cities, channels...), also call make_chart.
Finish with a final answer; never mention tool mechanics in the answer text."""


@dataclass
class LLMAction:
    kind: str  # "tool" | "final"
    tool_name: str = ""
    tool_args: dict[str, Any] = field(default_factory=dict)
    text: str = ""
    parse_error: str = ""
    # provider-specific bookkeeping (ignored by the orchestrator)
    tool_use_id: str = ""
    tool_call_id: str = ""


class BaseLLM:
    provider_name = "base"

    def start(self, question: str, tool_specs: list[dict]) -> LLMAction:  # pragma: no cover
        raise NotImplementedError

    def observe(self, feedback: dict) -> LLMAction:  # pragma: no cover
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Intent catalogue for the deterministic planner
# ---------------------------------------------------------------------------
@dataclass
class Intent:
    collection: str
    pipeline_fn: Callable[[str], list[dict]]
    multi_row: bool
    chart_title: str
    chart_type: str
    answer_fn: Callable[[list[dict], str], str]


def _year_of(question: str) -> int | None:
    match = re.search(r"\b(20\d{2})\b", question)
    return int(match.group(1)) if match else None


def _year_match(year: int) -> dict:
    return {
        "order_date": {
            "$gte": _dt.datetime(year, 1, 1),
            "$lt": _dt.datetime(year + 1, 1, 1),
        }
    }


def _completed_match(question: str) -> dict:
    match: dict = {"status": "completed"}
    year = _year_of(question)
    if year:
        match.update(_year_match(year))
    return match


def _single_metric(rows: list[dict], key: str) -> float | None:
    if not rows:
        return None
    value = rows[0].get(key)
    return float(value) if isinstance(value, (int, float)) else None


def _top_row(rows: list[dict]) -> dict | None:
    return rows[0] if rows else None


def _total_revenue_answer(rows: list[dict], question: str) -> str:
    value = _single_metric(rows, "total_revenue")
    if value is None:
        return "No completed orders matched that period."
    year = _year_of(question)
    return f"Total completed revenue{f' in {year}' if year else ''} was {format_inr(value)}."


def _aov_total_answer(rows: list[dict], question: str) -> str:
    value = _single_metric(rows, "avg_order_value")
    if value is None:
        return "No completed orders matched that period."
    return f"The average completed order value is {format_inr(value, decimals=2)}."


def _category_answer(rows: list[dict], question: str) -> str:
    top = _top_row(rows)
    if not top:
        return "No revenue data found."
    year = _year_of(question)
    return (f"{top.get('label')} leads with {format_inr(top.get('revenue', 0))} in revenue"
            f"{f' in {year}' if year else ''}, ahead of {len(rows) - 1} other categories.")


def _city_answer(rows: list[dict], question: str) -> str:
    top = _top_row(rows)
    if not top:
        return "No orders found."
    return f"{top.get('label')} placed the most orders ({int(top.get('orders', 0))}), ahead of {len(rows) - 1} other cities."


def _channel_aov_answer(rows: list[dict], question: str) -> str:
    if not rows:
        return "No completed orders found."
    lo, hi = rows[-1], rows[0]
    return (f"Average order value by channel ranges from {format_inr(lo.get('avg_order_value', 0), 2)} "
            f"({lo.get('label')}) to {format_inr(hi.get('avg_order_value', 0), 2)} ({hi.get('label')}).")


def _products_answer(rows: list[dict], question: str) -> str:
    top = _top_row(rows)
    if not top:
        return "No product revenue found."
    rest = ", ".join(str(r.get("label")) for r in rows[1:3])
    return (f"Top product by revenue is {top.get('label')} ({format_inr(top.get('revenue', 0))})"
            + (f", followed by {rest}." if rest else "."))


def _status_answer(rows: list[dict], question: str) -> str:
    top = _top_row(rows)
    if not top:
        return "No orders found."
    total = sum(int(r.get("orders", 0)) for r in rows)
    return f"{top.get('label')} is the most common status with {int(top.get('orders', 0))} of {total} orders."


def _month_answer(rows: list[dict], question: str) -> str:
    if not rows:
        return "No orders found for that period."
    peak = max(rows, key=lambda r: r.get("orders", 0))
    year = _year_of(question)
    return (f"Orders{' in ' + str(year) if year else ''} peaked in {peak.get('label')} "
            f"with {int(peak.get('orders', 0))} orders across {len(rows)} months.")


def _segment_answer(rows: list[dict], question: str) -> str:
    top = _top_row(rows)
    if not top:
        return "No customers found."
    return f"{top.get('label')} is the largest customer segment with {int(top.get('customers', 0))} customers."


INTENTS: dict[str, Intent] = {
    "total_revenue": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$group": {"_id": None, "total_revenue": {"$sum": "$total"}}},
        ],
        multi_row=False, chart_title="", chart_type="bar",
        answer_fn=_total_revenue_answer,
    ),
    "aov_total": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$group": {"_id": None, "avg_order_value": {"$avg": "$total"}}},
        ],
        multi_row=False, chart_title="", chart_type="bar",
        answer_fn=_aov_total_answer,
    ),
    "revenue_by_category": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$unwind": "$items"},
            {"$group": {"_id": "$items.category", "revenue": {"$sum": "$items.line_total"}}},
            {"$sort": {"revenue": -1}},
        ],
        multi_row=True, chart_title="Revenue by category", chart_type="bar",
        answer_fn=_category_answer,
    ),
    "orders_by_city": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$group": {"_id": "$city", "orders": {"$sum": 1}}},
            {"$sort": {"orders": -1}},
        ],
        multi_row=True, chart_title="Orders by city", chart_type="bar",
        answer_fn=_city_answer,
    ),
    "aov_by_channel": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$group": {"_id": "$channel", "avg_order_value": {"$avg": "$total"}, "orders": {"$sum": 1}}},
            {"$sort": {"avg_order_value": -1}},
        ],
        multi_row=True, chart_title="Average order value by channel", chart_type="bar",
        answer_fn=_channel_aov_answer,
    ),
    "top_products": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _completed_match(q)},
            {"$unwind": "$items"},
            {"$group": {"_id": "$items.product_name", "revenue": {"$sum": "$items.line_total"}}},
            {"$sort": {"revenue": -1}},
            {"$limit": 5},
        ],
        multi_row=True, chart_title="Top 5 products by revenue", chart_type="bar",
        answer_fn=_products_answer,
    ),
    "orders_by_status": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$group": {"_id": "$status", "orders": {"$sum": 1}}},
            {"$sort": {"orders": -1}},
        ],
        multi_row=True, chart_title="Orders by status", chart_type="pie",
        answer_fn=_status_answer,
    ),
    "orders_by_month": Intent(
        collection="orders",
        pipeline_fn=lambda q: [
            {"$match": _year_match(_year_of(q))} if _year_of(q) else {"$match": {}},
            {"$group": {"_id": "$month", "orders": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ],
        multi_row=True, chart_title="Orders per month", chart_type="line",
        answer_fn=_month_answer,
    ),
    "customers_by_segment": Intent(
        collection="customers",
        pipeline_fn=lambda q: [
            {"$group": {"_id": "$segment", "customers": {"$sum": 1}}},
            {"$sort": {"customers": -1}},
        ],
        multi_row=True, chart_title="Customers by segment", chart_type="pie",
        answer_fn=_segment_answer,
    ),
}

def detect_intent(question: str) -> str:
    q = question.lower()
    if "segment" in q or ("customer" in q and ("each" in q or "by segment" in q or "how many" in q)):
        return "customers_by_segment"
    if "category" in q:
        return "revenue_by_category"
    if "city" in q or "cities" in q:
        return "orders_by_city"
    if "product" in q:
        return "top_products"
    if "status" in q:
        return "orders_by_status"
    if "month" in q or "monthly" in q or "trend" in q:
        return "orders_by_month"
    if "channel" in q and ("avg" in q or "average" in q):
        return "aov_by_channel"
    if ("avg" in q or "average" in q) and "order" in q:
        return "aov_total"
    if "revenue" in q or "sales" in q or "sold" in q:
        return "total_revenue"
    return "orders_by_month"


# ---------------------------------------------------------------------------
# MockLLM - deterministic offline planner (with optional fault injection)
# ---------------------------------------------------------------------------
class MockLLM(BaseLLM):
    """Plays the role of an LLM deterministically, zero API keys required.

    With ``chaos=True`` the *first* aggregation attempt of each question is
    deliberately malformed (rotating through 5 violation types: $where JS,
    $out write, missing $group._id, over-length pipeline, $function JS).
    The guard rejects it, the orchestrator feeds the error back, and the mock
    emits the corrected pipeline - exactly the self-correction behaviour a
    real LLM is prompted to show. Used by the offline evaluation harness.
    """

    provider_name = "mock"

    def __init__(self, settings: Settings | None = None, chaos: bool | None = None, seed: int = 7) -> None:
        self.settings = settings or get_settings()
        self.chaos = self.settings.mock_chaos if chaos is None else chaos
        self.seed = seed
        self._reset()

    def _reset(self, question: str = "") -> None:
        self.question = question
        self.intent_key = detect_intent(question) if question else ""
        self.intent = INTENTS.get(self.intent_key)
        self.pointer = 0
        self.rows: list[dict] | None = None
        self.chaos_done = False
        self.qidx = getattr(self, "qidx", 0) + 1

    def _stages(self) -> list[str]:
        stages = ["discover", "schema", "aggregate"]
        if self.intent and self.intent.multi_row:
            stages.append("chart")
        stages.append("final")
        return stages

    # -- public protocol ---------------------------------------------------
    def start(self, question: str, tool_specs: list[dict]) -> LLMAction:
        self._reset(question)
        return self._next()

    def observe(self, feedback: dict) -> LLMAction:
        if feedback.get("tool") == "run_aggregation" and feedback.get("ok"):
            self.rows = feedback.get("rows") or []
        return self._next()

    # -- internals ----------------------------------------------------------
    def _next(self) -> LLMAction:
        stages = self._stages()
        while self.pointer < len(stages):
            stage = stages[self.pointer]
            if stage == "discover":
                self.pointer += 1
                return LLMAction("tool", tool_name="list_collections")
            if stage == "schema":
                self.pointer += 1
                return LLMAction("tool", tool_name="inspect_schema",
                                 tool_args={"collection": self.intent.collection})
            if stage == "aggregate":
                pipeline = self.intent.pipeline_fn(self.question)
                if self.chaos and not self.chaos_done:
                    self.chaos_done = True
                    return LLMAction("tool", tool_name="run_aggregation", tool_args={
                        "collection": self.intent.collection,
                        "pipeline": self._corrupt(pipeline),
                    })
                self.pointer += 1
                return LLMAction("tool", tool_name="run_aggregation", tool_args={
                    "collection": self.intent.collection, "pipeline": pipeline,
                })
            if stage == "chart":
                self.pointer += 1
                if self.rows and len(self.rows) > 1:
                    return LLMAction("tool", tool_name="make_chart", tool_args=self._chart_args())
                continue
            if stage == "final":
                self.pointer += 1
                return LLMAction("final", text=self.intent.answer_fn(self.rows or [], self.question))
        return LLMAction("final", text="I could not determine an answer from the data.")

    def _corrupt(self, pipeline: list[dict]) -> list[dict]:
        """Inject one of five rotating guard violations (deterministic)."""
        broken = [dict(stage) for stage in pipeline]
        variant = self.qidx % 5
        if variant == 0:
            broken.insert(1, {"$where": "this.total > 100"})
        elif variant == 1:
            broken.append({"$out": "temp_results"})
        elif variant == 2:
            for stage in broken:
                if "$group" in stage:
                    del stage["$group"]["_id"]
                    break
        elif variant == 3:
            broken += [{"$limit": 1}] * 11
        else:
            broken.insert(1, {"$function": {"body": "return true", "args": [], "lang": "js"}})
        return broken

    def _chart_args(self) -> dict:
        rows = self.rows or []
        labels, values = [], []
        for row in rows[:12]:
            value_key = next((k for k, v in row.items() if k != "label" and isinstance(v, (int, float))), None)
            if value_key is None:
                continue
            labels.append(str(row.get("label", "")))
            values.append(float(row[value_key]))
        return {
            "title": self.intent.chart_title,
            "chart_type": self.intent.chart_type,
            "labels": labels,
            "values": values,
        }


# ---------------------------------------------------------------------------
# Live providers
# ---------------------------------------------------------------------------
class AnthropicLLM(BaseLLM):
    """Claude function-calling loop (needs ``pip install anthropic`` + key)."""

    provider_name = "anthropic"

    def __init__(self, settings: Settings) -> None:
        if importlib.util.find_spec("anthropic") is None:
            raise RuntimeError("LLM_PROVIDER=anthropic requires: pip install anthropic")
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set")
        import anthropic

        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._model = settings.anthropic_model
        self._tools = [
            {"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
            for t in TOOL_SPECS
        ]
        self._messages: list[dict] = []
        self._last_tool_use_id = ""

    def start(self, question: str, tool_specs: list[dict]) -> LLMAction:
        self._messages = [{"role": "user", "content": question}]
        return self._step()

    def observe(self, feedback: dict) -> LLMAction:
        self._messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": self._last_tool_use_id,
                "content": json.dumps(feedback, default=str)[:8000],
            }],
        })
        return self._step()

    def _step(self) -> LLMAction:
        response = self._client.messages.create(
            model=self._model, max_tokens=1024, system=SYSTEM_PROMPT,
            tools=self._tools, messages=self._messages,
        )
        tool_block = next((b for b in response.content if getattr(b, "type", "") == "tool_use"), None)
        if tool_block is not None:
            # Record only the executed tool_use block so Anthropic never sees an unanswered tool_use_id.
            self._messages.append({
                "role": "assistant",
                "content": [tool_block.model_dump(exclude_none=True)],
            })
            self._last_tool_use_id = tool_block.id
            return LLMAction(
                "tool",
                tool_name=tool_block.name,
                tool_args=dict(tool_block.input or {}),
                tool_use_id=tool_block.id,
            )
        self._messages.append({
            "role": "assistant",
            "content": [b.model_dump(exclude_none=True) for b in response.content],
        })
        text = "".join(getattr(b, "text", "") for b in response.content)
        return LLMAction("final", text=text or "Done.")


class OpenAILLM(BaseLLM):
    """OpenAI-protocol function-calling loop (needs ``pip install openai`` + key).

    ``OPENAI_BASE_URL`` retargets this one class at any OpenAI-compatible
    service, so the same loop runs on GPT, Groq, Gemini, GitHub Models,
    OpenRouter or a local Ollama model - several of which are free.
    """

    provider_name = "openai"

    def __init__(self, settings: Settings) -> None:
        if importlib.util.find_spec("openai") is None:
            raise RuntimeError("LLM_PROVIDER=openai requires: pip install openai")
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set (use 'ollama' for local Ollama)")
        if not settings.openai_model:
            raise ValueError("OPENAI_MODEL is not set in .env")
        import openai

        # OPENAI_BASE_URL points the same client at Google Gemini or local Ollama
        # (both speak the OpenAI Chat Completions + tool-calling protocol).
        self._client = openai.OpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url or None,
        )
        self._model = settings.openai_model
        logger.info(
            "Initialized OpenAI-compatible LLM (model=%s, base_url=%s)",
            self._model,
            settings.openai_base_url or "default-openai",
        )
        self._tools = [
            {"type": "function", "function": {
                "name": t["name"], "description": t["description"], "parameters": t["parameters"],
            }}
            for t in TOOL_SPECS
        ]
        self._messages: list[dict] = []
        self._last_tool_call_id = ""

    def start(self, question: str, tool_specs: list[dict]) -> LLMAction:
        self._messages = [{"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "user", "content": question}]
        return self._step()

    def observe(self, feedback: dict) -> LLMAction:
        self._messages.append({
            "role": "tool",
            "tool_call_id": self._last_tool_call_id,
            "content": json.dumps(feedback, default=str)[:8000],
        })
        return self._step()

    def _step(self) -> LLMAction:
        response = self._client.chat.completions.create(
            model=self._model, messages=self._messages, tools=self._tools,
        )
        message = response.choices[0].message
        if message.tool_calls:
            # Record only the executed tool call so OpenAI/Gemini/Ollama never
            # reject the next turn for an unanswered tool_call_id.
            call = message.tool_calls[0]
            self._messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [call.model_dump()],
            })
            self._last_tool_call_id = call.id
            raw_args = call.function.arguments or "{}"
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError as exc:
                logger.warning("LLM emitted invalid JSON for %s: %s", call.function.name, exc)
                return LLMAction(
                    "tool",
                    tool_name=call.function.name,
                    tool_args={},
                    parse_error=f"Invalid JSON arguments for tool '{call.function.name}': {exc}",
                    tool_call_id=call.id,
                )
            if not isinstance(args, dict):
                return LLMAction(
                    "tool",
                    tool_name=call.function.name,
                    tool_args={},
                    parse_error=f"Tool arguments for '{call.function.name}' must be a JSON object, got {type(args).__name__}",
                    tool_call_id=call.id,
                )
            return LLMAction("tool", tool_name=call.function.name, tool_args=args, tool_call_id=call.id)
        self._messages.append({"role": "assistant", "content": message.content or ""})
        return LLMAction("final", text=message.content or "Done.")


def get_provider(settings: Settings | None = None) -> BaseLLM:
    settings = settings or get_settings()
    if settings.llm_provider == "mock":
        return MockLLM(settings)
    if settings.llm_provider == "anthropic":
        return AnthropicLLM(settings)
    if settings.llm_provider == "openai":
        return OpenAILLM(settings)
    raise ValueError(f"Unknown LLM_PROVIDER '{settings.llm_provider}' (use mock|anthropic|openai)")
