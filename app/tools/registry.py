"""Tool registry: the single source of truth for the agent's tool belt.

``TOOL_SPECS`` is what the LLM sees (JSON-schema function definitions);
``EXECUTORS`` is what actually runs. Keeping them together guarantees the
model-facing description never drifts from the implementation.
"""
from __future__ import annotations

from app.tools.mongo_tools import (
    list_collections_tool,
    make_chart_tool,
    run_aggregation_tool,
    inspect_schema_tool,
)

TOOL_SPECS = [
    {
        "name": "list_collections",
        "description": (
            "List the collections available in the database with document counts. "
            "Always call this first to discover what data exists."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "inspect_schema",
        "description": (
            "Inspect the fields, inferred types and coverage of one collection "
            "before writing any aggregation against it. Never guess field names."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "collection": {"type": "string", "description": "Collection name from list_collections"},
            },
            "required": ["collection"],
        },
    },
    {
        "name": "run_aggregation",
        "description": (
            "Validate and execute a READ-ONLY MongoDB aggregation pipeline. "
            "Only allowlisted stages are allowed ($match, $group, $sort, $project, "
            "$limit, $skip, $unwind, $addFields, $set, $count, $sample, $sortByCount, "
            "$facet, $lookup, $unionWith). $lookup and $unionWith are allowed only "
            "for allowed collections, and nested pipelines are validated recursively. "
            "Write operators ($out, $merge) and JavaScript ($where, $function, $accumulator) "
            "are blocked by the guard. Results are capped at MAX_RESULT_DOCS with maxTimeMS. "
            "If rejected, read the error and hint, fix the pipeline, and retry once."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "collection": {"type": "string", "description": "Collection to aggregate"},
                "pipeline": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": (
                        'MongoDB aggregation stages, e.g. [{"$match": {"status": "completed"}}, '
                        '{"$group": {"_id": "$city", "orders": {"$sum": 1}}}, {"$sort": {"orders": -1}}]'
                    ),
                },
            },
            "required": ["collection", "pipeline"],
        },
    },
    {
        "name": "make_chart",
        "description": (
            "Turn categorical results into a chart specification (bar, line, pie or area) "
            "for the frontend. Optional but recommended when rows are categorical."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "chart_type": {"type": "string", "enum": ["bar", "line", "pie", "area"]},
                "labels": {"type": "array", "items": {"type": "string"}},
                "values": {"type": "array", "items": {"type": "number"}},
            },
            "required": ["title", "chart_type", "labels", "values"],
        },
    },
]

EXECUTORS = {
    "list_collections": list_collections_tool,
    "inspect_schema": inspect_schema_tool,
    "run_aggregation": run_aggregation_tool,
    "make_chart": make_chart_tool,
}


def get_executor(name: str):
    return EXECUTORS.get(name)
