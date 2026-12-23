"""Serialization helpers: MongoDB documents contain datetimes and Decimals
that are not JSON-serializable by default."""
from __future__ import annotations

import datetime as _dt
from decimal import Decimal
from typing import Any


def serialize_value(value: Any) -> Any:
    """Convert one BSON-ish value into a JSON-safe value."""
    if isinstance(value, (_dt.datetime, _dt.date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serialize_value(v) for v in value]
    return value


def serialize_doc(doc: dict) -> dict:
    """Convert a full document (recursively) into JSON-safe form."""
    return {key: serialize_value(value) for key, value in doc.items()}


def truncate(text: str, limit: int = 120) -> str:
    """Shorten a string for compact step logs."""
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def format_inr(value: float, decimals: int = 0) -> str:
    """Format a number as Indian Rupees with Indian digit grouping (₹1,23,456).

    The Indian grouping convention (last 3 digits, then groups of 2) is used
    because the demo dataset models an India-based e-commerce business.
    """
    negative = value < 0
    value = abs(float(value))
    whole = f"{value:.{decimals}f}"
    integer, _, frac = whole.partition(".")
    if len(integer) > 3:
        head, tail = integer[:-3], integer[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        integer = ",".join(groups + [tail])
    out = f"₹{integer}" + (f".{frac}" if frac else "")
    return f"-{out}" if negative else out
