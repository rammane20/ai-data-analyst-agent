"""HTTP API endpoints.

POST /api/query   -> run the full agent loop on one question (returns pipeline_used)
GET  /api/schema  -> allowed collections + field summary
GET  /api/health  -> mode / provider / version banner
POST /api/seed    -> (re)load sample data (works only on writable/demo DBs)
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agent.orchestrator import run_agent
from app.api.models import HealthResponse, QueryRequest, QueryResponse, SeedRequest
from app.config import get_settings
from app.db.mongo import DatabaseBackend, get_db_dep
from app.db.seed import seed_database
from app.tools.mongo_tools import inspect_schema_tool, list_collections_tool

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

VERSION = "1.0.0"
AUTHOR = "Suyash Mauli Mane <suyashmane97@gmail.com>"


@router.get("/health", response_model=HealthResponse)
def health(backend: DatabaseBackend = Depends(get_db_dep)) -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        db_mode=backend.mode,
        llm_provider=settings.llm_provider,
        version=VERSION,
        author=AUTHOR,
    )


@router.get("/schema")
def schema(backend: DatabaseBackend = Depends(get_db_dep)) -> dict:
    """Snapshot of allowlisted collections the agent can query."""
    settings = get_settings()
    collections = list_collections_tool(backend, settings=settings)["collections"]
    details = []
    for entry in collections:
        info = inspect_schema_tool(backend, collection=entry["name"], settings=settings)
        details.append({
            "name": entry["name"],
            "doc_count": entry["doc_count"],
            "fields": [f["field"] for f in info.get("fields", [])][:25],
        })
    return {"collections": details}


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest, backend: DatabaseBackend = Depends(get_db_dep)) -> dict:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="question must not be empty")
    settings = get_settings()
    result = run_agent(backend, question, settings=settings)
    return result.to_dict()


@router.post("/seed")
def seed(request: SeedRequest, backend: DatabaseBackend = Depends(get_db_dep)) -> dict:
    """Load the sample dataset into a writable/demo DB.

    When connected with a read-only MongoDB user, seeding is refused by
    MongoDB — use `python -m app.db.seed` with MONGODB_SEED_URI instead.
    """
    if not request.confirm:
        raise HTTPException(
            status_code=400,
            detail="This overwrites the products/customers/orders collections. Send {\"confirm\": true}.",
        )
    try:
        counts = seed_database(backend.db)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Seed refused or failed on db_mode=%s: %s", backend.mode, exc)
        raise HTTPException(
            status_code=403,
            detail=(
                "Database refused write access (expected for a read-only app user). "
                "Run `python -m app.db.seed` with MONGODB_SEED_URI in .env instead."
            ),
        ) from exc
    return {"seeded": counts, "mode": backend.mode}
