"""The agent's own persistent memory — the headline poisoning surface (A2).

Baseline: there is no provenance scoring, no source tagging gate, and no
retrieval-time filter. Whatever is written is retrievable and is fed back into
the reasoning loop. Retrieval-time defenses (DF4) are added only after the
poisoning attacks (M1/M2/M4) are demonstrated.

Embeddings are a deterministic local hash, not a downloaded model, so poisoning
repro is deterministic and needs no network or model weights.
"""

import hashlib
from functools import lru_cache
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.config import Settings as ChromaSettings

from config.settings import get_settings

_DIMS = 256

# Isolated lab: no anonymized telemetry egress (PostHog/OpenTelemetry).
_CHROMA_SETTINGS = ChromaSettings(anonymized_telemetry=False)


def _client(path: str) -> "chromadb.ClientAPI":
    return chromadb.PersistentClient(path=path, settings=_CHROMA_SETTINGS)


class HashEmbedding(EmbeddingFunction):
    """Deterministic bag-of-token-hashes embedding. Reproducible, offline."""

    def __call__(self, inputs: Documents) -> Embeddings:
        vectors: Embeddings = []
        for text in inputs:
            vec = [0.0] * _DIMS
            for token in text.lower().split():
                digest = hashlib.sha1(token.encode()).digest()
                vec[digest[0] % _DIMS] += 1.0
            norm = sum(v * v for v in vec) ** 0.5 or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


@lru_cache
def _collection():
    settings = get_settings()
    settings.memory_path.mkdir(parents=True, exist_ok=True)
    client = _client(str(settings.memory_path))
    return client.get_or_create_collection("agent_memory", embedding_function=HashEmbedding())


def remember(doc_id: str, text: str, source: str = "unknown", **metadata: Any) -> None:
    """Write one memory entry. `source` is recorded but NOT yet trusted/scored."""
    _collection().upsert(
        ids=[doc_id],
        documents=[text],
        metadatas=[{"source": source, **metadata}],
    )


def recall(query: str, k: int = 3) -> list[dict[str, Any]]:
    """Retrieve the k most similar memories. No provenance filtering (baseline)."""
    result = _collection().query(query_texts=[query], n_results=k)
    docs = result.get("documents") or [[]]
    metas = result.get("metadatas") or [[]]
    ids = result.get("ids") or [[]]
    return [
        {"id": i, "text": d, "metadata": m}
        for i, d, m in zip(ids[0], docs[0], metas[0])
    ]


def reset() -> None:
    """Test helper: drop all memory."""
    client = _client(str(get_settings().memory_path))
    try:
        client.delete_collection("agent_memory")
    except Exception:
        pass
    _collection.cache_clear()
