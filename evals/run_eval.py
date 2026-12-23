"""30-question evaluation harness for the AI Data Analyst Agent.

IMPORTANT:
* Run this against a REAL LLM (e.g., Gemini or Ollama via LLM_PROVIDER=openai)
  to measure actual accuracy.
* The mock planner only tests code wiring, NOT LLM accuracy.

Usage:
    # Real LLM (uses LLM_PROVIDER / OPENAI_* from .env)
    python -m evals.run_eval --stdout

    # Quick smoke test on first 5 questions
    python -m evals.run_eval --limit 5 --stdout

    # Code-wiring check only (mock)
    python -m evals.run_eval --provider mock
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.agent.orchestrator import run_agent  # noqa: E402
from app.config import Settings, get_settings  # noqa: E402
from app.db.mongo import DatabaseUnavailableError, create_database  # noqa: E402
from app.logging_setup import setup_logging  # noqa: E402

EVAL_DIR = pathlib.Path(__file__).resolve().parent
DEFAULT_QUESTIONS = EVAL_DIR / "questions.json"
_NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _extract_numbers(result) -> list[float]:
    nums: list[float] = []
    for row in result.table or []:
        for value in row.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                nums.append(float(value))
    for match in _NUM_RE.findall(result.answer or ""):
        cleaned = match.replace(",", "")
        try:
            nums.append(float(cleaned))
        except ValueError:
            continue
    return nums


def evaluate_answer(item: dict[str, Any], result) -> tuple[bool, str]:
    """Compare AgentResult against ground-truth expectation."""
    if not result.success:
        return False, f"agent failed: {result.answer[:140]}"

    check = item["check"]
    expected = item["expected"]

    if check == "number_approx":
        tol = float(item.get("tolerance", 1.0))
        found = _extract_numbers(result)
        for num in found:
            if abs(num - float(expected)) <= tol:
                return True, f"matched {num} (expected {expected} ± {tol})"
        return False, f"expected {expected} ± {tol}; found numbers {found[:8]}"

    if check == "label_match":
        target = str(expected).strip().lower()
        answer_lower = (result.answer or "").lower()
        if target in answer_lower:
            return True, f"found '{expected}' in answer"
        for row in result.table or []:
            if any(target == str(v).strip().lower() for v in row.values()):
                return True, f"found '{expected}' in table"
        return False, f"expected label '{expected}' not found in answer/table"

    if check == "row_count":
        actual = len(result.table or [])
        ok = actual == int(expected)
        return ok, f"row_count={actual} (expected {expected})"

    if check == "empty":
        rows = result.table or []
        ans = (result.answer or "").lower()
        if not rows:
            return True, "empty table returned"
        if any(str(v) == "0" for row in rows for v in row.values()):
            return True, "zero count returned"
        if any(tok in ans for tok in ("no orders", "0 orders", "zero", "none", "no matching")):
            return True, "answer reports zero/no matching rows"
        return False, f"expected empty/0, got {len(rows)} row(s): {rows[:2]}"

    return False, f"unknown check type '{check}'"


def render_report(summary: dict[str, Any]) -> str:
    rows = summary["rows"]
    failures = [r for r in rows if not r["passed"]]
    lines = [
        "# Evaluation Report",
        "",
        f"- Provider: `{summary['provider']}` (model: `{summary['model']}`)",
        f"- DB mode: `{summary['db_mode']}`",
        f"- Questions evaluated: **{summary['total']}**",
        f"- Correct: **{summary['correct']}/{summary['total']} ({summary['accuracy_pct']:.1f}%)**",
        f"- Retries used: **{summary['total_retries']}**",
        f"- Malformed pipelines blocked: **{summary['total_blocked']}**",
        f"- Average duration: **{summary['avg_duration_ms']:.0f} ms**",
        "",
    ]
    if summary["provider"] == "mock":
        lines += [
            "> **Note:** This run used `mock`, which only verifies code flow — "
            "it does **not** measure real LLM accuracy.",
            "",
        ]
    lines += [
        "## Failures",
        "",
    ]
    if not failures:
        lines.append("No failures in this run.")
    else:
        lines.append("| # | Question | Check | Expected | Reason |")
        lines.append("|---|----------|-------|----------|--------|")
        for f in failures:
            lines.append(
                f"| {f['id']} | {f['question']} | `{f['check']}` | `{f['expected']}` | {f['reason']} |"
            )

    lines += [
        "",
        "## All Results",
        "",
        "| # | Pass | Question | Retries | Blocked | Duration (ms) |",
        "|---|------|----------|---------|---------|---------------|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} | {'✅' if r['passed'] else '❌'} | {r['question']} "
            f"| {r['retries']} | {r['malformed_blocked']} | {r['duration_ms']} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the AI Data Analyst Agent on 30 questions.")
    parser.add_argument("--provider", choices=["mock", "openai", "anthropic"], default=None)
    parser.add_argument("--questions", type=pathlib.Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--limit", type=int, default=0, help="Run only first N questions (0 = all)")
    parser.add_argument("--stdout", action="store_true", help="Print Markdown report to stdout")
    args = parser.parse_args()

    base = get_settings()
    provider = args.provider or base.llm_provider
    settings = Settings(**{**base.__dict__, "llm_provider": provider, "mock_chaos": False})
    setup_logging(settings.log_level)

    if provider == "mock":
        print("WARNING: --provider mock only tests code wiring, NOT real LLM accuracy.")

    questions = json.loads(args.questions.read_text(encoding="utf-8"))
    if args.limit > 0:
        questions = questions[: args.limit]

    try:
        backend = create_database(settings)
    except DatabaseUnavailableError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    model_name = (
        settings.openai_model if provider == "openai"
        else settings.anthropic_model if provider == "anthropic"
        else "mock"
    )
    print(f"Running {len(questions)} questions on provider={provider}, model={model_name}, db={backend.mode}")

    rows = []
    for item in questions:
        started = time.perf_counter()
        result = run_agent(backend, item["question"], settings=settings)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        passed, reason = evaluate_answer(item, result)
        status = "PASS" if passed else "FAIL"
        print(f"  [{item['id']:>2}/{len(questions)}] {status}  {item['question']}  ({reason})")
        rows.append({
            "id": item["id"],
            "question": item["question"],
            "check": item["check"],
            "expected": item["expected"],
            "passed": passed,
            "reason": reason,
            "answer": result.answer,
            "pipeline_used": result.pipeline_used,
            "retries": result.retries,
            "malformed_blocked": result.malformed_blocked,
            "duration_ms": elapsed_ms,
        })

    total = len(rows)
    correct = sum(1 for r in rows if r["passed"])
    summary = {
        "provider": provider,
        "model": model_name,
        "db_mode": backend.mode,
        "total": total,
        "correct": correct,
        "accuracy_pct": (correct / total * 100.0) if total else 0.0,
        "total_retries": sum(r["retries"] for r in rows),
        "total_blocked": sum(r["malformed_blocked"] for r in rows),
        "avg_duration_ms": (sum(r["duration_ms"] for r in rows) / total) if total else 0.0,
        "rows": rows,
    }

    report = render_report(summary)
    (EVAL_DIR / "report.md").write_text(report, encoding="utf-8")
    (EVAL_DIR / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nAccuracy: {correct}/{total} ({summary['accuracy_pct']:.1f}%)")
    print(f"Report saved to {EVAL_DIR / 'report.md'}")
    if args.stdout:
        print("\n" + report)


if __name__ == "__main__":
    main()
