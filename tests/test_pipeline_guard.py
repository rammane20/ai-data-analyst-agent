"""Unit tests for the read-only pipeline guard."""
from __future__ import annotations

import pytest

from app.validation.pipeline_guard import (
    PipelineValidationError,
    validate_and_clean,
    validate_collection,
)

VALID = [
    {"$match": {"status": "completed"}},
    {"$group": {"_id": "$city", "orders": {"$sum": 1}}},
    {"$sort": {"orders": -1}},
]


def test_valid_pipeline_passes_and_gets_result_cap():
    cleaned = validate_and_clean(VALID, max_stages=10, max_docs=50)
    assert cleaned[-1] == {"$limit": 50}
    assert len(cleaned) == len(VALID) + 1


def test_existing_limit_is_clamped_not_duplicated():
    cleaned = validate_and_clean(VALID + [{"$limit": 5000}], max_stages=10, max_docs=100)
    assert cleaned[-1] == {"$limit": 100}
    assert sum(1 for s in cleaned if "$limit" in s) == 1


def test_count_pipeline_gets_no_extra_limit():
    cleaned = validate_and_clean([{"$match": {"status": "completed"}}, {"$count": "n"}])
    assert {"$count": "n"} == cleaned[-1]


def test_where_javascript_is_banned():
    with pytest.raises(PipelineValidationError) as err:
        validate_and_clean(VALID + [{"$where": "this.total > 100"}])
    assert "$where" in str(err.value)


def test_accumulator_is_banned_nested():
    sneaky = [{
        "$group": {
            "_id": "$city",
            "bad": {"$accumulator": {"init": "function(){return 0}", "lang": "js"}},
        }
    }]
    with pytest.raises(PipelineValidationError) as err:
        validate_and_clean(sneaky)
    assert "$accumulator" in str(err.value)


def test_nested_banned_operator_is_caught():
    sneaky = [
        {"$match": {"$expr": {"$function": {"body": "return true", "args": [], "lang": "js"}}}},
        {"$group": {"_id": None, "n": {"$sum": 1}}},
    ]
    with pytest.raises(PipelineValidationError) as err:
        validate_and_clean(sneaky)
    assert "$function" in str(err.value)


def test_out_and_merge_writes_are_banned():
    with pytest.raises(PipelineValidationError):
        validate_and_clean(VALID + [{"$out": "hacked"}])
    with pytest.raises(PipelineValidationError):
        validate_and_clean(VALID + [{"$merge": {"into": "hacked"}}])


def test_group_without_id_is_rejected():
    with pytest.raises(PipelineValidationError) as err:
        validate_and_clean([{"$group": {"total": {"$sum": "$total"}}}])
    assert "_id" in str(err.value)


def test_too_many_stages_rejected():
    with pytest.raises(PipelineValidationError) as err:
        validate_and_clean([{"$limit": 1}] * 12)
    assert "maximum allowed" in str(err.value)


def test_bad_sort_direction_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$sort": {"orders": "desc"}}])


def test_limit_zero_and_bool_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$limit": 0}])
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$limit": True}])


def test_negative_skip_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$skip": -5}])


def test_unknown_stage_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$search": {"text": {"query": "x", "path": "y"}}}])


def test_empty_pipeline_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([])
    with pytest.raises(PipelineValidationError):
        validate_and_clean("not a list")


def test_multi_operator_stage_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$match": {}, "$limit": 1}, {"$group": {"_id": None}}])


def test_long_regex_rejected():
    with pytest.raises(PipelineValidationError):
        validate_and_clean([{"$match": {"city": {"$regex": "a" * 300}}}])


def test_lookup_allowed_collection_passes_and_limits_nested():
    pipeline = [{
        "$lookup": {
            "from": "customers",
            "localField": "customer_id",
            "foreignField": "customer_id",
            "as": "customer",
            "pipeline": [{"$project": {"city": 1, "segment": 1}}],
        }
    }]
    cleaned = validate_and_clean(pipeline, max_docs=25)
    assert cleaned[-1] == {"$limit": 25}
    assert cleaned[0]["$lookup"]["pipeline"][-1] == {"$limit": 25}


def test_lookup_disallowed_collection_or_missing_from_rejected():
    with pytest.raises(PipelineValidationError, match="not allowed"):
        validate_and_clean([{"$lookup": {"from": "secrets", "localField": "a", "foreignField": "b", "as": "s"}}])
    with pytest.raises(PipelineValidationError, match="from"):
        validate_and_clean([{"$lookup": {"localField": "a", "foreignField": "b", "as": "s"}}])


def test_union_with_allowed_and_disallowed():
    ok = validate_and_clean([{"$unionWith": "products"}], max_docs=10)
    assert ok[-1] == {"$limit": 10}
    ok_dict = validate_and_clean(
        [{"$unionWith": {"coll": "orders", "pipeline": [{"$match": {"status": "completed"}}]}}],
        max_docs=10,
    )
    assert ok_dict[0]["$unionWith"]["pipeline"][-1] == {"$limit": 10}

    with pytest.raises(PipelineValidationError, match="not allowed"):
        validate_and_clean([{"$unionWith": "system.users"}])
    with pytest.raises(PipelineValidationError, match="not allowed"):
        validate_and_clean([{"$unionWith": {"coll": "admin_audit"}}])


def test_nested_attacks_in_lookup_union_and_facet_are_blocked():
    with pytest.raises(PipelineValidationError, match=r"\$out"):
        validate_and_clean([{"$lookup": {"from": "customers", "as": "c", "pipeline": [{"$out": "pwn"}]}}])

    with pytest.raises(PipelineValidationError, match=r"\$merge"):
        validate_and_clean([{"$unionWith": {"coll": "orders", "pipeline": [{"$merge": {"into": "pwn"}}]}}])

    with pytest.raises(PipelineValidationError, match=r"\$where"):
        validate_and_clean([{"$facet": {"branch": [{"$match": {"$where": "1 == 1"}}]}}])

    with pytest.raises(PipelineValidationError, match=r"\$function"):
        validate_and_clean([{
            "$lookup": {
                "from": "products",
                "as": "p",
                "pipeline": [{"$addFields": {"x": {"$function": {"body": "return 1", "args": [], "lang": "js"}}}}],
            }
        }])

    with pytest.raises(PipelineValidationError, match="not allowed"):
        validate_and_clean([{
            "$facet": {
                "sneaky": [{"$lookup": {"from": "users", "localField": "a", "foreignField": "b", "as": "u"}}]
            }
        }])


def test_excess_nesting_depth_rejected():
    deep = {"$match": {"status": "completed"}}
    for _ in range(5):
        deep = {"$facet": {"a": [deep]}}
    with pytest.raises(PipelineValidationError, match="depth"):
        validate_and_clean([deep])


def test_validate_collection():
    assert validate_collection("orders", ("customers", "products", "orders")) == "orders"
    with pytest.raises(PipelineValidationError):
        validate_collection("", ("customers", "products", "orders"))
    with pytest.raises(PipelineValidationError):
        validate_collection("system.users", ("customers", "products", "orders"))
