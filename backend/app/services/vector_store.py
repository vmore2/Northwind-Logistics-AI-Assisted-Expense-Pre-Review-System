"""ChromaDB vector store wrapper for policy document retrieval."""

from __future__ import annotations

import logging
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.services.llm_client import get_embeddings, get_embedding

logger = logging.getLogger(__name__)

_chroma_client: chromadb.PersistentClient | None = None
COLLECTION_NAME = "northwind_policies"


def get_chroma_client() -> chromadb.PersistentClient:
    """Get or create the ChromaDB persistent client."""
    global _chroma_client
    if _chroma_client is None:
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=str(settings.chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


def get_or_create_collection() -> chromadb.Collection:
    """Get or create the policy collection."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_policy_chunks(
    chunks: list[dict],
    batch_size: int = 50,
) -> int:
    """
    Add policy chunks to the vector store.
    Each chunk: {id, text, metadata: {doc_id, doc_title, section, page, chunk_index}}
    """
    collection = get_or_create_collection()

    # Check if already populated
    existing = collection.count()
    if existing > 0:
        logger.info(f"Collection already has {existing} chunks — skipping ingestion")
        return existing

    total_added = 0
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        ids = [c["id"] for c in batch]
        metadatas = [c["metadata"] for c in batch]

        # Get embeddings
        embeddings = get_embeddings(texts)

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        total_added += len(batch)
        logger.info(f"Added batch {i // batch_size + 1} ({total_added}/{len(chunks)} chunks)")

    return total_added


def query_policies(
    query: str,
    n_results: int = 8,
    filter_doc_ids: list[str] | None = None,
) -> list[dict]:
    """
    Query the policy vector store and return relevant chunks.
    Returns list of {text, metadata, distance}
    """
    collection = get_or_create_collection()

    if collection.count() == 0:
        logger.warning("Policy collection is empty — no chunks to query")
        return []

    query_embedding = get_embedding(query)

    where_filter = None
    if filter_doc_ids:
        where_filter = {"doc_id": {"$in": filter_doc_ids}}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    if results["documents"] and results["documents"][0]:
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            chunks.append({
                "text": doc,
                "metadata": meta,
                "distance": dist,
            })

    return chunks


def reset_collection():
    """Delete and recreate the collection (for re-ingestion)."""
    client = get_chroma_client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    return get_or_create_collection()
