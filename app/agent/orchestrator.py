"""The agent orchestrator: schema -> LLM JSON -> validate -> execute -> retry once.

Flow per question::

    user question
        -> LLM inspects collections & schema
        -> LLM emits JSON aggregation pipeline
        -> Pipeline guard validates (allowlist, nested checks, $limit, collection)
        -> Read-only MongoDB executes with maxTimeMS
        -> On parse/validation/DB error: send error back to LLM and retry ONCE
        -> Return answer, table, chart spec, validated pipeline_used, and step log
"""
from __future__ import annotations

import logging
import time
from typing import Any

from app.agent.llm import get_provider
from app.agent.schema import AgentResult, AgentStep, ChartSpec
from app.config import Settings, get_settings
from app.db.mongo import DatabaseUnavailableError
from app.tools.registry import TOOL_SPECS, get_executor
from app.utils.serialize import truncate

logger = logging.getLogger(__name__)


def _execute_tool(backend, action, settings: Settings) -> dict:
    """Run one tool call, converting any failure into a structured observation."""
    if getattr(action, "parse_error", ""):
        return {
            "ok": False,
            "tool": action.tool_name,
            "parse_error": True,
            "error": action.parse_error,
            "hint": "Return a valid JSON object matching the tool parameter schema and retry.",
        }

    executor = get_executor(action.tool_name)
    if executor is None:
        return {
            "ok": False,
            "tool": action.tool_name,
            "error": f"unknown tool '{action.tool_name}'",
            "hint": "Use one of: list_collections, inspect_schema, run_aggregation, make_chart.",
        }
    try:
        result = executor(backend, settings=settings, **action.tool_args)
    except TypeError as exc:
        return {
            "ok": False,
            "tool": action.tool_name,
            "error": f"bad arguments for {action.tool_name}: {exc}",
            "hint": "Re-check the tool's parameter schema.",
        }
    except Exception as exc:  # noqa: BLE001 - convert any runtime crash into structured feedback
        return {
            "ok": False,
            "tool": action.tool_name,
            "error": f"{type(exc).__name__}: {truncate(str(exc), 200)}",
            "hint": "Fix the call and retry.",
        }
    result.setdefault("ok", True)
    result.setdefault("tool", action.tool_name)
    return result


def _slim_args(tool_name: str, args: dict[str, Any]) -> dict:
    """Compact arguments for step logs (full validated pipeline is stored in pipeline_used)."""
    slim = {k: v for k, v in args.items() if k != "pipeline"}
    if "pipeline" in args:
        pipeline = args["pipeline"]
        if isinstance(pipeline, list):
            slim["pipeline_ops"] = [
                next(iter(s)) if isinstance(s, dict) and s else "?" for s in pipeline
            ]
            slim["pipeline_len"] = len(pipeline)
    return slim


def run_agent(backend, question: str, settings: Settings | None = None) -> AgentResult:
    """Answer one natural-language question. Never raises; always returns AgentResult."""
    started = time.perf_counter()
    settings = settings or get_settings()
    try:
        return _run_agent_loop(backend, question, settings)
    except DatabaseUnavailableError as exc:
        logger.error("Database unavailable during query: %s", exc)
        return AgentResult(
            question=question,
            answer=f"The database is unavailable, so this question could not be answered. ({truncate(str(exc), 220)})",
            success=False,
            provider=settings.llm_provider,
            db_mode=getattr(backend, "mode", ""),
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
    except Exception as exc:  # noqa: BLE001 - broken provider must not HTTP 500 the API
        detail = truncate(f"{type(exc).__name__}: {exc}", 220)
        logger.error("Agent planner failed: %s", detail)
        return AgentResult(
            question=question,
            answer=(
                f"The AI planner is unavailable, so this question could not be answered. "
                f"({detail}) Check your LLM provider settings in .env."
            ),
            success=False,
            provider=settings.llm_provider,
            db_mode=getattr(backend, "mode", ""),
            duration_ms=int((time.perf_counter() - started) * 1000),
        )


def _run_agent_loop(backend, question: str, settings: Settings) -> AgentResult:
    provider = get_provider(settings)
    started = time.perf_counter()
    logger.info("Starting agent run (provider=%s, max_retries=%d)", provider.provider_name, settings.max_retries)

    steps: list[AgentStep] = []
    table: list[dict] | None = None
    chart: ChartSpec | None = None
    pipeline_used: list[dict] | None = None
    collection_used = ""
    retries = 0
    blocked = 0
    answer = ""
    exhausted = True

    action = provider.start(question, TOOL_SPECS)
    for step_no in range(1, settings.max_agent_steps + 1):
        if action.kind == "final":
            answer = (action.text or "").strip()
            exhausted = False
            break

        feedback = _execute_tool(backend, action, settings)
        ok = bool(feedback.get("ok"))
        detail = feedback.get("summary") or feedback.get("error") or ""
        steps.append(
            AgentStep(
                step_no=step_no,
                tool=action.tool_name,
                args=_slim_args(action.tool_name, action.tool_args),
                ok=ok,
                detail=truncate(str(detail), 160),
            )
        )

        if action.tool_name == "run_aggregation":
            if ok:
                table = feedback.get("rows", [])
                pipeline_used = feedback.get("pipeline_used")
                collection_used = feedback.get("collection", "")
                if not table:
                    logger.info("Aggregation on '%s' returned 0 rows (empty result).", collection_used)
            else:
                if feedback.get("validation_error"):
                    blocked += 1
                if retries >= settings.max_retries:
                    logger.warning("Stopping after %d retry attempt(s); last error: %s", retries, detail)
                    answer = (
                        f"I could not run a valid query after {retries} "
                        f"{'retry' if retries == 1 else 'retries'}. "
                        f"Last error: {truncate(str(detail), 180)}"
                    )
                    exhausted = True
                    break
                retries += 1
                logger.info("Feeding error back to LLM for retry %d/%d: %s", retries, settings.max_retries, detail)
        elif action.tool_name == "make_chart" and ok:
            spec = feedback.get("chart") or {}
            chart = ChartSpec(
                title=spec.get("title", ""),
                type=spec.get("type", "bar"),
                labels=spec.get("labels", []),
                values=spec.get("values", []),
            )

        action = provider.observe(feedback)

    if exhausted and not answer:
        answer = "I could not complete this request within the step budget. Please rephrase the question."

    duration_ms = int((time.perf_counter() - started) * 1000)
    logger.info(
        "Agent run finished (success=%s, retries=%d, blocked=%d, duration_ms=%d)",
        bool(answer) and not exhausted,
        retries,
        blocked,
        duration_ms,
    )
    return AgentResult(
        question=question,
        answer=answer,
        success=bool(answer) and not exhausted,
        table=table,
        chart=chart,
        pipeline_used=pipeline_used,
        collection_used=collection_used,
        steps=steps,
        provider=getattr(provider, "provider_name", settings.llm_provider),
        db_mode=getattr(backend, "mode", ""),
        retries=retries,
        malformed_blocked=blocked,
        duration_ms=duration_ms,
    )
