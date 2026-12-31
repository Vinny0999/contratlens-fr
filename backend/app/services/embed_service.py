import threading
from typing import List

from loguru import logger

from app.core.config import settings
from app.core.errors import EmbeddingError


class EmbeddingService:
    """Generates embeddings locally with sentence-transformers."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        # E5 models are trained with these prefixes and need them to work properly
        is_e5 = "e5-" in model_name.lower()
        self._query_prefix = "query: " if is_e5 else ""
        self._passage_prefix = "passage: " if is_e5 else ""
        self._model = None
        self._lock = threading.Lock()

    def _load_model(self):
        """Load the model on first use: it is slow, and downloaded the first time."""
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info(f"Loading embedding model: {self.model_name}")
                try:
                    self._model = SentenceTransformer(self.model_name)
                except Exception as e:
                    logger.error(f"Cannot load the embedding model: {e}")
                    raise EmbeddingError(
                        "Le modèle de recherche n'a pas pu être chargé. La première fois, le "
                        "backend a besoin d'un accès à Internet pour le télécharger."
                    ) from e
        return self._model

    def embed_query(self, text: str) -> List[float]:
        return self._load_model().encode(self._query_prefix + text).tolist()

    def embed_passages(self, texts: List[str]) -> List[List[float]]:
        passages = [self._passage_prefix + text for text in texts]
        return self._load_model().encode(passages, show_progress_bar=False).tolist()


# Shared, so that the model is only loaded once
embedder = EmbeddingService(settings.EMBEDDING_MODEL)
