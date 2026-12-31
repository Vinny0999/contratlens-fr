import re
import threading
from typing import List, Optional

import chromadb
from loguru import logger

from app.core.config import settings
from app.models.chunk import Chunk, ChunkWithScore


class RetrievalService:
    """Stores and searches document passages in ChromaDB."""

    def __init__(self, path: str, embedding_model: str):
        self._path = path
        # Embeddings of two models cannot be compared: one collection per model
        slug = re.sub(r"[^a-z0-9]+", "-", embedding_model.lower()).strip("-")
        self._collection_name = f"contracts-{slug}"[:200]
        self._collection = None
        self._max_batch_size = 0
        self._lock = threading.Lock()

    def _get_collection(self):
        with self._lock:
            if self._collection is None:
                client = chromadb.PersistentClient(
                    path=self._path,
                    settings=chromadb.Settings(anonymized_telemetry=False),
                )
                self._collection = client.get_or_create_collection(
                    name=self._collection_name,
                    metadata={"hnsw:space": "cosine"},
                    embedding_function=None,  # Embeddings are always provided
                )
                self._max_batch_size = client.get_max_batch_size()
        return self._collection

    def replace_document(
        self, document_id: str, chunks: List[Chunk], embeddings: List[List[float]]
    ) -> None:
        """Store the passages of a document, replacing those of a previous indexing."""
        collection = self._get_collection()
        collection.delete(where={"document_id": document_id})
        for start in range(0, len(chunks), self._max_batch_size):
            batch = chunks[start:start + self._max_batch_size]
            collection.add(
                ids=[chunk.id for chunk in batch],
                embeddings=embeddings[start:start + self._max_batch_size],
                documents=[chunk.chunk_text for chunk in batch],
                # ChromaDB does not accept None in metadata: leave the key out
                metadatas=[
                    chunk.model_dump(
                        include={"document_id", "page_number", "section_title"}, exclude_none=True
                    )
                    for chunk in batch
                ],
            )
        logger.info(f"Stored {len(chunks)} passages for document {document_id}")

    def has_document(self, document_id: str) -> bool:
        found = self._get_collection().get(where={"document_id": document_id}, limit=1, include=[])
        return bool(found["ids"])

    def retrieve(
        self, query_embedding: List[float], document_id: Optional[str] = None
    ) -> List[ChunkWithScore]:
        """Return the most relevant passages, from one document or from all of them."""
        results = self._get_collection().query(
            query_embeddings=[query_embedding],
            n_results=settings.TOP_K_RETRIEVAL,
            where={"document_id": document_id} if document_id else None,
        )

        passages = []
        for chunk_id, distance, metadata, text in zip(
            results["ids"][0],
            results["distances"][0],
            results["metadatas"][0],
            results["documents"][0],
            strict=True,
        ):
            score = 1.0 - distance  # Cosine distance: 0 = identical
            if score >= settings.MIN_RELEVANCE_SCORE:
                chunk = Chunk(id=chunk_id, chunk_text=text, **metadata)
                passages.append(ChunkWithScore(chunk=chunk, score=score))
        return passages


retrieval = RetrievalService(settings.CHROMA_PERSIST_DIRECTORY, settings.EMBEDDING_MODEL)
