"""AI Data Analyst Agent - FastAPI application entrypoint.

Run:  uvicorn app.main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import AUTHOR, VERSION, router
from app.config import get_settings
from app.db.mongo import DatabaseUnavailableError, get_db_dep
from app.logging_setup import setup_logging

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger("ai-data-analyst-agent")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("AI Data Analyst Agent v%s starting", VERSION)
    try:
        backend = get_db_dep()
        logger.info("DB mode: %s | LLM provider: %s", backend.mode, settings.llm_provider)
    except DatabaseUnavailableError as exc:
        logger.warning("Database not reachable at startup: %s", exc)
    yield


app = FastAPI(
    title="AI Data Analyst Agent",
    description=(
        "Multi-step LLM agent that answers plain-English questions by generating, "
        "validating and executing read-only MongoDB aggregation pipelines. "
        "Includes a read-only pipeline guard, maxTimeMS cap, and retry-once loop."
    ),
    version=VERSION,
    contact={"name": "Suyash Mauli Mane", "email": "suyashmane97@gmail.com"},
    lifespan=lifespan,
)


@app.exception_handler(DatabaseUnavailableError)
async def database_unavailable_handler(_: Request, exc: DatabaseUnavailableError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(router)


@app.get("/")
def root() -> dict:
    db_mode = "unavailable"
    try:
        db_mode = get_db_dep().mode
    except DatabaseUnavailableError:
        pass
    return {
        "app": "AI Data Analyst Agent",
        "version": VERSION,
        "author": AUTHOR,
        "db_mode": db_mode,
        "llm_provider": settings.llm_provider,
        "docs": "/docs",
        "endpoints": {
            "query": "POST /api/query",
            "schema": "GET /api/schema",
            "health": "GET /api/health",
        },
    }
