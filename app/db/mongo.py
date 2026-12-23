"""Database backends.

Two interchangeable backends behind one small interface:

* :class:`MongoBackend`  - real MongoDB (Docker with auth / Atlas) via PyMongo.
  Connects using ``MONGODB_URI`` (which should have ONLY the ``read`` role).
* :class:`DemoBackend`   - ``mongomock`` in-memory database seeded with the
  deterministic sample dataset when ``MONGODB_URI`` is left empty (used for
  offline unit tests and zero-setup demos).

If ``MONGODB_URI`` IS configured and MongoDB is unreachable, this module raises
:class:`DatabaseUnavailableError` with a clear, password-masked message
instead of silently serving fake data.
"""
from __future__ import annotations

import logging
from typing import Protocol

from app.config import Settings, get_settings
from app.db.seed import build_sample_data, seed_database
from app.logging_setup import mask_uri

logger = logging.getLogger(__name__)


class DatabaseUnavailableError(RuntimeError):
    """Raised when the configured MongoDB instance cannot be reached."""


class DatabaseBackend(Protocol):
    mode: str

    @property
    def db(self): ...  # noqa: D102 - simple structural protocol


class MongoBackend:
    """Real MongoDB / Atlas connection (use a read-only user URI for the app)."""

    def __init__(self, uri: str, db_name: str, timeout_ms: int = 5000) -> None:
        from pymongo import MongoClient  # lazy import so offline runs stay light
        from pymongo.errors import PyMongoError

        safe_uri = mask_uri(uri)
        try:
            self._client = MongoClient(
                uri,
                serverSelectionTimeoutMS=timeout_ms,
                appname="ai-data-analyst-agent",
            )
            self._client.admin.command("ping")  # fail fast on bad host/credentials
        except PyMongoError as exc:
            logger.error("MongoDB connection failed for %s: %s", safe_uri, exc)
            raise DatabaseUnavailableError(
                f"Cannot connect to MongoDB at {safe_uri} (db={db_name}). "
                f"Check that Docker/MongoDB is running and credentials in .env are valid. "
                f"Details: {type(exc).__name__}"
            ) from exc

        self.db = self._client[db_name]
        self.mode = "mongodb"
        logger.info("Connected to MongoDB at %s (db=%s)", safe_uri, db_name)

    def collection_counts(self) -> dict[str, int]:
        return {
            name: self.db[name].estimated_document_count()
            for name in sorted(self.db.list_collection_names())
        }


class DemoBackend:
    """In-memory MongoDB (mongomock) seeded with the sample dataset."""

    def __init__(self, seed: int = 42) -> None:
        import mongomock

        self._client = mongomock.MongoClient()
        self.db = self._client["ai_analyst"]
        seed_database(self.db, build_sample_data(seed=seed))
        self.mode = "demo (in-memory sample data)"
        logger.info("Initialized DemoBackend (mongomock, seed=%d)", seed)

    def collection_counts(self) -> dict[str, int]:
        return {
            name: self.db[name].count_documents({})
            for name in sorted(self.db.list_collection_names())
        }


def create_database(
    settings: Settings | None = None,
    allow_fallback: bool = False,
) -> DatabaseBackend:
    """Build the database backend.

    * If ``MONGODB_URI`` is set, connects to real MongoDB. On failure, raises
      :class:`DatabaseUnavailableError` unless ``allow_fallback=True``.
    * If ``MONGODB_URI`` is empty, returns :class:`DemoBackend` for offline
      tests/demos.
    """
    settings = settings or get_settings()
    if settings.mongodb_uri:
        try:
            return MongoBackend(settings.mongodb_uri, settings.mongodb_db)
        except DatabaseUnavailableError:
            if not allow_fallback:
                raise
            logger.warning("MONGODB_URI unreachable; falling back to DemoBackend because allow_fallback=True.")
    logger.info("MONGODB_URI is empty; running on DemoBackend (in-memory sample data).")
    return DemoBackend()


_database_singleton: DatabaseBackend | None = None


def get_db_dep() -> DatabaseBackend:
    """FastAPI dependency returning a cached backend instance."""
    global _database_singleton  # noqa: PLW0603
    if _database_singleton is None:
        _database_singleton = create_database()
    return _database_singleton


def reset_db_cache() -> None:
    """Clear the cached database dependency (handy for tests)."""
    global _database_singleton  # noqa: PLW0603
    _database_singleton = None
