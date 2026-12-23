"""Free embeddings via the MongoDB Model API (Voyage AI by MongoDB).

MongoDB Atlas exposes Voyage AI embedding models through an OpenAI-shaped
endpoint (``https://ai.mongodb.com/v1/embeddings``) using a *model API key*
created in the Atlas UI (keys start with ``al-``). This is free and is the
embedding layer for the planned Atlas Vector Search / hybrid-RAG upgrade -
no separate Voyage AI account or payment needed.

Usage::

    from app.config import get_settings
    from app.db.embeddings import VoyageEmbedder

    embedder = VoyageEmbedder(get_settings())
    vectors = embedder.embed(["total revenue by year", "top products"])
"""
from __future__ import annotations

import logging
from typing import Any

import requests

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class VoyageEmbedder:
    """Thin client for MongoDB's hosted Voyage embedding endpoint."""

    provider_name = "mongodb-model-api"  # Voyage AI served by MongoDB

    def __init__(self, settings: Settings | None = None, timeout: float = 30.0) -> None:
        self.settings = settings or get_settings()
        self.timeout = timeout

    @property
    def available(self) -> bool:
        return bool(self.settings.mongodb_model_api_key)

    def _require_key(self) -> str:
        if not self.settings.mongodb_model_api_key:
            raise RuntimeError(
                "Embeddings need MONGODB_MODEL_API_KEY (Atlas -> Model API -> "
                "Create Model API Key). See FREE_SETUP.md."
            )
        return self.settings.mongodb_model_api_key

    def embed(self, texts: list[str], input_type: str = "document") -> list[list[float]]:
        """Embed a batch of texts, returning one vector per input text.

        ``input_type``: "document" for corpus text, "query" for search queries
        (Voyage models are trained to distinguish the two).
        """
        if not texts:
            return []
        key = self._require_key()
        url = f"{self.settings.mongodb_model_endpoint.rstrip('/')}/embeddings"
        payload: dict[str, Any] = {
            "model": self.settings.voyage_model,
            "input": list(texts),
            "input_type": input_type,
        }
        try:
            response = requests.post(
                url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise RuntimeError(f"Embedding request failed: {exc}") from exc
        if response.status_code != 200:
            raise RuntimeError(
                f"Embedding API returned HTTP {response.status_code}: {response.text[:200]}"
            )
        data = response.json().get("data", [])
        if len(data) != len(texts):
            raise RuntimeError(f"Embedding API returned {len(data)} vectors for {len(texts)} inputs")
        return [item["embedding"] for item in data]

    def embed_one(self, text: str, input_type: str = "document") -> list[float]:
        """Convenience wrapper for a single text."""
        return self.embed([text], input_type=input_type)[0]
