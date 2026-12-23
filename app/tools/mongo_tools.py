"""Executable tools the agent can call.

Each tool is a plain function ``(backend, **kwargs) -> dict``. Results are
JSON-safe dicts that are fed back to the LLM verbatim, so the model can plan
its next step from real observations.
"""
from __future__ import annotations

import datetime as _dt
from collections import Counter

from app.db.seed import CATEGORIES, CITIES, CHANNELS, SEGMENTS
from app.utils.serialize import serialize_doc, truncate

SCHEMA_SAMPLE_SIZE = 100


# ---------------------------------------------------------------- list_collections
def list_collections_tool(backend, settings=None, **_: dict) -> dict:
    from app.config import get_settings

    cfg = settings or get_settings()
    allowed = set(cfg.allowed_collections)
    counts = {k: v for k, v in backend.collection_counts().items() if k in allowed}
    return {
        "collections": [
            {"name": name, "doc_count": count} for name, count in sorted(counts.items())
        ],
        "summary": f"{len(counts)} collections available: {', '.join(sorted(counts))}",
    }


# ------------------------------------------------------------------ inspect_schema
def _infer_type(value) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (_dt.datetime, _dt.date)):
        return "date"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "null"


def _flatten(doc: dict, prefix: str = "", out: dict | None = None) -> dict:
    """Flatten one nesting level: objects become ``a.b``, arrays of objects
    become ``items[].field`` so the LLM sees the real analytical surface."""
    if out is None:
        out = {}
    for key, value in doc.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            _flatten(value, f"{path}.", out)
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            out[f"{path}[]"] = "array<object>"
            for sub_key in value[0]:
                out[f"{path}[].{sub_key}"] = _infer_type(value[0][sub_key])
        else:
            out[path] = _infer_type(value)
    return out


def inspect_schema_tool(backend, collection: str = "", settings=None, **_: dict) -> dict:
    from app.config import get_settings
    from app.validation.pipeline_guard import PipelineValidationError, validate_collection

    cfg = settings or get_settings()
    try:
        collection = validate_collection(collection, cfg.allowed_collections)
    except PipelineValidationError as exc:
        return {"ok": False, "error": str(exc), "hint": exc.hint}
    col = backend.db[collection]
    total = col.count_documents({})
    if total == 0:
        return {"ok": False, "error": f"collection '{collection}' is empty. Allowed: "
                f"{sorted(cfg.allowed_collections)}"}
    sample = list(col.find({}).limit(SCHEMA_SAMPLE_SIZE))
    field_types: Counter = Counter()
    examples: dict[str, object] = {}
    for doc in sample:
        flat = _flatten(serialize_doc(doc))
        for field_name, ftype in flat.items():
            field_types[field_name] += 1
            examples.setdefault(field_name, ftype)
    fields = [
        {"field": name, "type": examples[name], "seen_in": f"{count}/{len(sample)} sampled docs"}
        for name, count in sorted(field_types.items())
    ]
    return {
        "collection": collection,
        "doc_count": total,
        "fields": fields,
        "summary": (f"'{collection}' has {total} docs. Key fields: "
                    + ", ".join(f"{f['field']}({f['type']})" for f in fields[:18])),
    }


# ----------------------------------------------------------------- run_aggregation
def run_aggregation_tool(backend, collection: str = "", pipeline=None, settings=None, **_: dict) -> dict:
    from app.config import get_settings
    from app.validation.pipeline_guard import (
        PipelineValidationError,
        validate_and_clean,
        validate_collection,
    )

    cfg = settings or get_settings()
    if pipeline is None:
        pipeline = []
    try:
        collection = validate_collection(collection, cfg.allowed_collections)
        clean = validate_and_clean(
            pipeline,
            max_stages=cfg.max_pipeline_stages,
            max_docs=cfg.max_result_docs,
            allowed_collections=cfg.allowed_collections,
        )
    except PipelineValidationError as exc:
        return {
            "ok": False,
            "validation_error": True,
            "error": str(exc),
            "stage_index": exc.stage_index,
            "banned_operator": exc.banned_operator,
            "hint": exc.hint,
        }
    try:
        col = backend.db[collection]
        try:
            cursor = col.aggregate(clean, maxTimeMS=cfg.max_time_ms)
        except TypeError:
            # Older mongomock versions do not accept maxTimeMS keyword arg
            cursor = col.aggregate(clean)
        rows = [serialize_doc(doc) for doc in cursor]
    except Exception as exc:  # e.g. timeout, DB down, or invalid field syntax
        return {
            "ok": False,
            "validation_error": False,
            "error": f"database rejected the pipeline: {type(exc).__name__}: {truncate(str(exc), 200)}",
            "hint": "Check field names against inspect_schema and stage syntax, then retry.",
        }
    rows = [_normalize_row(r) for r in rows]
    return {
        "ok": True,
        "collection": collection,
        "pipeline_used": clean,
        "row_count": len(rows),
        "rows": rows,
        "truncated": len(rows) >= cfg.max_result_docs,
        "summary": f"{len(rows)} row(s) returned",
    }


def _normalize_row(row: dict) -> dict:
    """Rename ``_id`` group keys to friendlier labels for display."""
    out = {}
    for key, value in row.items():
        if key == "_id":
            out["metric" if value is None else "label"] = value
        else:
            out[key] = value
    return out


# --------------------------------------------------------------------- make_chart
ALLOWED_CHART_TYPES = {"bar", "line", "pie", "area"}


def make_chart_tool(backend=None, title: str = "", chart_type: str = "bar",
                    labels=None, values=None, **_: dict) -> dict:
    labels = list(labels or [])
    values = list(values or [])
    if chart_type not in ALLOWED_CHART_TYPES:
        return {"ok": False, "error": f"chart_type must be one of {sorted(ALLOWED_CHART_TYPES)}"}
    if not title or not labels or len(labels) != len(values):
        return {"ok": False,
                "error": "make_chart needs a title, and equal-length non-empty labels/values lists"}
    if len(labels) > 50:
        return {"ok": False, "error": "charts are capped at 50 points; aggregate harder first"}
    try:
        values = [round(float(v), 2) for v in values]
    except (TypeError, ValueError):
        return {"ok": False, "error": "values must all be numeric"}
    return {
        "ok": True,
        "chart": {"title": title, "type": chart_type, "labels": [str(l) for l in labels], "values": values},
        "summary": f"{chart_type} chart '{title}' with {len(labels)} points",
    }


# Known categorical dimensions - used by the mock planner and the eval harness.
KNOWN_DIMENSIONS = {
    "categories": CATEGORIES, "cities": CITIES, "channels": CHANNELS, "segments": SEGMENTS,
}
