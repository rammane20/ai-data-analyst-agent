"""Dataclasses describing agent steps, results, and schema prompt helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentStep:
    """One observable action the agent took (tool call or validation event)."""

    step_no: int
    tool: str
    args: dict[str, Any] = field(default_factory=dict)
    ok: bool = True
    detail: str = ""

    def to_dict(self) -> dict:
        return {
            "step_no": self.step_no,
            "tool": self.tool,
            "args": self.args,
            "ok": self.ok,
            "detail": self.detail,
        }


@dataclass
class ChartSpec:
    """A frontend-agnostic chart description rendered by Streamlit/React."""

    title: str
    type: str  # bar | line | pie | area
    labels: list[str]
    values: list[float]

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "type": self.type,
            "labels": self.labels,
            "values": self.values,
        }


@dataclass
class AgentResult:
    """Everything one user question produces (API + Streamlit contract)."""

    question: str
    answer: str
    success: bool
    table: list[dict] | None = None
    chart: ChartSpec | None = None
    pipeline_used: list[dict] | None = None
    collection_used: str = ""
    steps: list[AgentStep] = field(default_factory=list)
    provider: str = "mock"
    db_mode: str = ""
    retries: int = 0                 # tool/pipeline errors the agent retried
    malformed_blocked: int = 0       # unsafe/malformed pipelines blocked by guard
    duration_ms: int = 0

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answer": self.answer,
            "success": self.success,
            "table": self.table,
            "chart": self.chart.to_dict() if self.chart else None,
            "pipeline_used": self.pipeline_used,
            "collection_used": self.collection_used,
            "steps": [s.to_dict() for s in self.steps],
            "provider": self.provider,
            "db_mode": self.db_mode,
            "retries": self.retries,
            "malformed_blocked": self.malformed_blocked,
            "duration_ms": self.duration_ms,
        }


def format_schema_for_prompt(collections: list[dict]) -> str:
    """Render inspected collection schemas into a compact text block for the LLM."""
    if not collections:
        return "No accessible collections found."
    lines: list[str] = []
    for col in collections:
        name = col.get("name", "?")
        count = col.get("doc_count", 0)
        fields = col.get("fields", [])
        if fields and isinstance(fields[0], dict):
            field_text = ", ".join(f"{f['field']} ({f['type']})" for f in fields)
        else:
            field_text = ", ".join(str(f) for f in fields)
        lines.append(f"- {name} ({count} docs): {field_text}")
    return "\n".join(lines)
