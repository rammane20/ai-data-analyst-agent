"""Shared logging setup and secret-masking helpers."""
from __future__ import annotations

import logging
import re

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_URI_CREDS_RE = re.compile(r"(mongodb(?:\+srv)?://)([^:@/\s]+):([^@/\s]+)@")


def mask_uri(uri: str) -> str:
    """Hide username/password inside a MongoDB URI before logging it."""
    if not uri:
        return ""
    return _URI_CREDS_RE.sub(r"\1***:***@", uri)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logging once without duplicating handlers."""
    normalized = (level or "INFO").strip().upper()
    if normalized not in _VALID_LEVELS:
        normalized = "INFO"

    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(level=getattr(logging, normalized), format=_LOG_FORMAT)
    else:
        root.setLevel(getattr(logging, normalized))
