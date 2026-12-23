"""Pydantic request/response models for the HTTP API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """One natural-language question for the agent."""

    question: str = Field(min_length=1, max_length=500, description="Plain-English analytical question")
    session_id: str | None = Field(default=None, description="Optional client-side session id")


class QueryResponse(BaseModel):
    """Structured answer returned by POST /api/query."""

    question: str
    answer: str
    success: bool
    table: list[dict[str, Any]] | None = None
    chart: dict[str, Any] | None = None
    pipeline_used: list[dict[str, Any]] | None = None
    collection_used: str = ""
    steps: list[dict[str, Any]] = Field(default_factory=list)
    provider: str = "mock"
    db_mode: str = ""
    retries: int = 0
    malformed_blocked: int = 0
    duration_ms: int = 0


class SeedRequest(BaseModel):
    """Confirmation guard for the destructive /api/seed endpoint."""

    confirm: bool = Field(default=False, description="Must be true to overwrite collections")


class HealthResponse(BaseModel):
    status: str
    db_mode: str
    llm_provider: str
    version: str
    author: str
