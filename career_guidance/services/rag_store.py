"""Local ChromaDB store for PathStep RAG chunks."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from django.conf import settings

from .rag_corpus import CorpusChunk, tokenize
from .rag_metadata import chroma_metadata, stored_metadata_fields

COLLECTION = getattr(settings, "RAG_COLLECTION", "pathstep_docs")
EMBED_DIM = 384


class PathStepEmbeddingFunction:
    """Deterministic hashed bag-of-words embedding (no model download)."""

    def name(self) -> str:
        return "pathstep-hashed-bow"

    def __call__(self, input):
        return [_embed_text(text) for text in input]


def _embed_text(text: str) -> list[float]:
    """Hash tokens into a fixed-size bag-of-words vector (no downloaded model)."""
    vector = [0.0] * EMBED_DIM
    for token in tokenize(text):
        digest = hashlib.md5(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "little") % EMBED_DIM
        vector[index] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def chroma_client(persist_dir: Path | None = None):
    """Persistent Chroma client under CHROMA_DIR (created if missing)."""
    import chromadb

    directory = Path(persist_dir) if persist_dir else Path(settings.CHROMA_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(directory))


def _collection(client):
    return client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def upsert_chunks(chunks: list[CorpusChunk], persist_dir: Path | None = None) -> int:
    """Replace the collection with the supplied chunks."""
    if not chunks:
        return 0
    client = chroma_client(persist_dir)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    collection = _collection(client)
    documents = [f"{chunk.title}\n{chunk.text}" for chunk in chunks]
    embed = PathStepEmbeddingFunction()
    collection.upsert(
        ids=[f"{chunk.doc_id}-{index}" for index, chunk in enumerate(chunks)],
        embeddings=embed(documents),
        documents=documents,
        metadatas=[chroma_metadata(chunk) for chunk in chunks],
    )
    return len(chunks)


def query_chroma(
    question: str,
    *,
    limit: int = 8,
    persist_dir: Path | None = None,
    min_similarity: float | None = None,
) -> list[tuple[CorpusChunk, float]]:
    """Return Chroma hits at or above the similarity threshold."""
    threshold = (
        settings.RAG_MIN_SIMILARITY if min_similarity is None else min_similarity
    )
    try:
        collection = _collection(chroma_client(persist_dir))
        if collection.count() == 0:
            return []
        embed = PathStepEmbeddingFunction()
        result = collection.query(
            query_embeddings=embed([question]),
            n_results=min(limit, collection.count()),
            include=["documents", "metadatas", "distances"],
        )
    except Exception:
        return []

    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    hits: list[tuple[CorpusChunk, float]] = []
    for document, metadata, distance in zip(documents, metadatas, distances, strict=False):
        similarity = 1.0 - float(distance or 1.0)  # Chroma cosine distance → similarity
        if similarity < threshold:
            continue
        meta = metadata or {}
        title = str(meta.get("title") or "Guidance note")
        body = document or ""
        if body.startswith(f"{title}\n"):
            body = body[len(title) + 1 :]
        hits.append(
            (
                CorpusChunk(
                    doc_id=str(meta.get("doc_id") or ""),
                    title=title,
                    source=str(meta.get("source") or ""),
                    text=body,
                    **stored_metadata_fields(meta),
                ),
                similarity,
            )
        )
    return hits
