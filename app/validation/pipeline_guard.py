"""The pipeline guard - the security core of the agent.

The LLM is treated as untrusted input. Every aggregation pipeline it proposes
must pass :func:`validate_and_clean` before touching MongoDB:

* Allows only an explicit whitelist of read-only stages (``ALLOWED_STAGES``).
* Blocks ``$out``, ``$merge``, ``$where``, ``$function``, ``$accumulator``
  and dangerous introspection/search stages at top level AND nested anywhere
  inside expressions or sub-pipelines.
* Allows ``$lookup`` and ``$unionWith`` ONLY when targeting a collection in
  ``allowed_collections``, and recursively validates their nested ``pipeline``.
* Recursively validates every branch inside ``$facet``.
* Enforces structural checks (``$group._id``, valid ``$sort``, positive integer
  ``$limit``, non-negative integer ``$skip``, payload/regex/depth caps).
* Clamps or injects a trailing ``$limit`` so no query can return more than
  ``max_docs`` documents.
"""
from __future__ import annotations

import copy
import json
import logging
from typing import Any, Iterable

logger = logging.getLogger(__name__)

DEFAULT_ALLOWED_COLLECTIONS: tuple[str, ...] = ("customers", "products", "orders")

ALLOWED_STAGES = {
    "$match", "$group", "$sort", "$project", "$limit", "$skip",
    "$unwind", "$addFields", "$set", "$count", "$sample", "$sortByCount",
    "$facet", "$lookup", "$unionWith",
}

BANNED_OPERATORS = {
    # server-side JS execution
    "$where", "$function", "$accumulator",
    # write / side-effect operators
    "$out", "$merge",
    # unreviewed search / geo / introspection stages
    "$search", "$searchMeta", "$geoNear", "$indexStats", "$collStats",
    "$currentOp", "$listSessions", "$listLocalSessions", "$planCacheStats",
}

MAX_SERIALIZED_CHARS = 20_000
MAX_REGEX_CHARS = 200
MAX_NESTING_DEPTH = 3

DEFAULT_HINT = (
    "Rewrite the pipeline using only read-only allowlisted stages "
    "($match, $group, $sort, $project, $limit, $skip, $unwind, $addFields, "
    "$set, $count, $sample, $sortByCount, $facet, $lookup, $unionWith). "
    "Do not use $out, $merge, $where, $function, or $accumulator, and only "
    "reference allowed collections in $lookup/$unionWith."
)


class PipelineValidationError(ValueError):
    """Raised when an LLM-proposed pipeline fails security validation."""

    def __init__(
        self,
        reason: str,
        stage_index: int | None = None,
        hint: str = DEFAULT_HINT,
        banned_operator: str | None = None,
    ) -> None:
        self.reason = reason
        self.stage_index = stage_index
        self.hint = hint
        self.banned_operator = banned_operator
        location = f" (stage {stage_index})" if stage_index is not None else ""
        super().__init__(f"{reason}{location}")


def validate_collection(
    collection: str,
    allowed_collections: Iterable[str] = DEFAULT_ALLOWED_COLLECTIONS,
) -> str:
    """Ensure a collection name is non-empty and in the allowlist."""
    allowed = tuple(allowed_collections)
    allowed_set = set(allowed)
    if not isinstance(collection, str) or not collection.strip():
        raise PipelineValidationError(
            f"collection must be one of {sorted(allowed_set)}",
            hint=f"Choose a collection from: {', '.join(sorted(allowed_set))}.",
        )
    name = collection.strip()
    if name not in allowed_set:
        raise PipelineValidationError(
            f"collection '{name}' is not allowed. Allowed: {sorted(allowed_set)}",
            hint=f"Choose a collection from: {', '.join(sorted(allowed_set))}.",
        )
    return name


def _find_banned(node: Any, path: str = "stage") -> tuple[str, str] | None:
    """Depth-first search for banned operators nested anywhere in a stage."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in BANNED_OPERATORS:
                return key, f"{path}.{key}"
            found = _find_banned(value, f"{path}.{key}")
            if found:
                return found
    elif isinstance(node, list):
        for i, item in enumerate(node):
            found = _find_banned(item, f"{path}[{i}]")
            if found:
                return found
    return None


def _check_regex(node: Any, stage_index: int) -> None:
    """Reject oversized $regex patterns anywhere inside a stage."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$regex" and isinstance(value, str) and len(value) > MAX_REGEX_CHARS:
                raise PipelineValidationError(
                    f"$regex pattern longer than {MAX_REGEX_CHARS} chars is not allowed",
                    stage_index=stage_index,
                )
            _check_regex(value, stage_index)
    elif isinstance(node, list):
        for item in node:
            _check_regex(item, stage_index)


def _apply_limit(stages: list[dict], max_docs: int) -> list[dict]:
    """Clamp trailing $limit to max_docs, or append one (unless ending in $count/$facet)."""
    last_op = next(iter(stages[-1]))
    if last_op == "$limit":
        if stages[-1]["$limit"] > max_docs:
            stages[-1]["$limit"] = max_docs
    elif last_op not in ("$count", "$facet"):
        stages.append({"$limit": max_docs})
    return stages


def _validate_stages(
    pipeline: Any,
    max_stages: int,
    max_docs: int,
    allowed_set: set[str],
    depth: int,
    context: str,
) -> list[dict]:
    if depth > MAX_NESTING_DEPTH:
        raise PipelineValidationError(
            f"nested pipeline depth exceeds maximum ({MAX_NESTING_DEPTH}) in {context}"
        )
    if not isinstance(pipeline, list) or not pipeline:
        raise PipelineValidationError(
            f"{context} must be a non-empty JSON array of stage objects"
        )
    if len(pipeline) > max_stages:
        raise PipelineValidationError(
            f"{context} has {len(pipeline)} stages; maximum allowed is {max_stages}. Merge or drop stages."
        )

    for i, stage in enumerate(pipeline):
        if not isinstance(stage, dict) or len(stage) != 1:
            raise PipelineValidationError(
                f"each stage in {context} must be an object with exactly one stage operator",
                stage_index=i,
            )
        op = next(iter(stage))
        if op in BANNED_OPERATORS:
            raise PipelineValidationError(
                f"'{op}' is a banned operator (write-capable or JavaScript execution)",
                stage_index=i,
                banned_operator=op,
            )
        if op not in ALLOWED_STAGES:
            raise PipelineValidationError(
                f"unknown stage '{op}'. Allowed read-only stages: {sorted(ALLOWED_STAGES)}",
                stage_index=i,
            )
        if len(json.dumps(stage, default=str)) > MAX_SERIALIZED_CHARS:
            raise PipelineValidationError(f"stage '{op}' payload is too large", stage_index=i)

        banned = _find_banned(stage, op)
        if banned:
            raise PipelineValidationError(
                f"banned operator '{banned[0]}' is nested inside stage '{op}' (at {banned[1]})",
                stage_index=i,
                banned_operator=banned[0],
            )
        _check_regex(stage[op], i)

        spec = stage[op]
        if op == "$group":
            if not isinstance(spec, dict) or "_id" not in spec:
                raise PipelineValidationError(
                    "$group must define '_id' (use null for whole-set grouping)", stage_index=i
                )
        elif op == "$sort":
            if not isinstance(spec, dict) or not spec:
                raise PipelineValidationError("$sort requires a non-empty object", stage_index=i)
            for field_name, direction in spec.items():
                if direction not in (1, -1):
                    raise PipelineValidationError(
                        f"$sort field '{field_name}' must be 1 (asc) or -1 (desc)", stage_index=i
                    )
        elif op == "$limit":
            if not isinstance(spec, int) or isinstance(spec, bool) or spec < 1:
                raise PipelineValidationError("$limit requires a positive integer (>= 1)", stage_index=i)
        elif op == "$skip":
            if not isinstance(spec, int) or isinstance(spec, bool) or spec < 0:
                raise PipelineValidationError("$skip requires a non-negative integer (>= 0)", stage_index=i)
        elif op == "$unwind":
            if not (isinstance(spec, str) and spec.startswith("$")) and not isinstance(spec, dict):
                raise PipelineValidationError("$unwind expects a path like '$items'", stage_index=i)
        elif op == "$count":
            if not isinstance(spec, str) or not spec.isidentifier():
                raise PipelineValidationError("$count expects an output field name", stage_index=i)
        elif op == "$sample":
            if not isinstance(spec, dict) or not isinstance(spec.get("size"), int) or isinstance(spec.get("size"), bool) or spec["size"] < 1:
                raise PipelineValidationError("$sample requires {'size': positive_int}", stage_index=i)
            if spec["size"] > max_docs:
                spec["size"] = max_docs
        elif op == "$lookup":
            if not isinstance(spec, dict) or not isinstance(spec.get("from"), str):
                raise PipelineValidationError(
                    "$lookup requires an object with a string 'from' collection",
                    stage_index=i,
                    banned_operator="$lookup",
                )
            target = spec["from"].strip()
            if target not in allowed_set:
                raise PipelineValidationError(
                    f"$lookup target collection '{target}' is not allowed. Allowed: {sorted(allowed_set)}",
                    stage_index=i,
                    banned_operator="$lookup",
                )
            if "pipeline" in spec:
                spec["pipeline"] = _validate_stages(
                    spec["pipeline"], max_stages, max_docs, allowed_set,
                    depth + 1, f"{context}[{i}].$lookup.pipeline",
                )
        elif op == "$unionWith":
            if isinstance(spec, str):
                target = spec.strip()
                if target not in allowed_set:
                    raise PipelineValidationError(
                        f"$unionWith target collection '{target}' is not allowed. Allowed: {sorted(allowed_set)}",
                        stage_index=i,
                        banned_operator="$unionWith",
                    )
            elif isinstance(spec, dict) and isinstance(spec.get("coll"), str):
                target = spec["coll"].strip()
                if target not in allowed_set:
                    raise PipelineValidationError(
                        f"$unionWith target collection '{target}' is not allowed. Allowed: {sorted(allowed_set)}",
                        stage_index=i,
                        banned_operator="$unionWith",
                    )
                if "pipeline" in spec:
                    spec["pipeline"] = _validate_stages(
                        spec["pipeline"], max_stages, max_docs, allowed_set,
                        depth + 1, f"{context}[{i}].$unionWith.pipeline",
                    )
            else:
                raise PipelineValidationError(
                    "$unionWith must be an allowed collection name or {'coll': ..., 'pipeline': [...]}",
                    stage_index=i,
                    banned_operator="$unionWith",
                )
        elif op == "$facet":
            if not isinstance(spec, dict) or not spec:
                raise PipelineValidationError(
                    "$facet requires a non-empty object mapping names to sub-pipelines",
                    stage_index=i,
                )
            for branch_name, sub_pipeline in spec.items():
                if not isinstance(branch_name, str) or not branch_name:
                    raise PipelineValidationError("$facet keys must be non-empty strings", stage_index=i)
                spec[branch_name] = _validate_stages(
                    sub_pipeline, max_stages, max_docs, allowed_set,
                    depth + 1, f"{context}[{i}].$facet.{branch_name}",
                )

    return _apply_limit(pipeline, max_docs)


def validate_and_clean(
    pipeline: Any,
    max_stages: int = 10,
    max_docs: int = 200,
    allowed_collections: Iterable[str] | None = None,
) -> list[dict]:
    """Validate an LLM-proposed pipeline and return a hardened deep copy."""
    allowed_set = set(allowed_collections or DEFAULT_ALLOWED_COLLECTIONS)
    cleaned = copy.deepcopy(pipeline)
    try:
        return _validate_stages(cleaned, max_stages, max_docs, allowed_set, depth=0, context="pipeline")
    except PipelineValidationError as exc:
        logger.warning("Pipeline guard rejected pipeline: %s", exc)
        raise
