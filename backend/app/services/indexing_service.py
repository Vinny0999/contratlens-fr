import uuid

from loguru import logger

from app.core.config import settings
from app.core.errors import AppError
from app.models.chunk import Chunk
from app.models.document import DocumentResponse, DocumentStatus
from app.services.chunk_service import ChunkService
from app.services.embed_service import embedder
from app.services.files import read_document
from app.services.retrieval_service import retrieval
from app.services.store import store

chunker = ChunkService(settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)


def index_document(document_id: str) -> None:
    """Parse, chunk, embed and store a document, then record the outcome."""
    document = store.get_document(document_id)
    if document is None:
        logger.error(f"Document {document_id} not found")
        return

    try:
        num_pages = _index(document)
    except AppError as e:
        logger.warning(f"Document {document_id} cannot be indexed: {e}")
        store.update_document(document_id, status=DocumentStatus.FAILED, error_message=str(e))
    except Exception:
        logger.exception(f"Error indexing document {document_id}")
        store.update_document(
            document_id,
            status=DocumentStatus.FAILED,
            error_message="L'indexation a échoué. Consultez les logs du backend pour le détail.",
        )
    else:
        store.update_document(
            document_id, status=DocumentStatus.INDEXED, num_pages=num_pages, error_message=None
        )


def _index(document: DocumentResponse):
    parsed = read_document(document)
    chunks = [
        Chunk(
            id=str(uuid.uuid4()),
            document_id=document.id,
            chunk_text=passage["text"],
            section_title=passage["section_title"],
            page_number=passage["page_number"],
        )
        for passage in chunker.chunk(parsed)
    ]
    embeddings = embedder.embed_passages([_text_to_embed(chunk) for chunk in chunks])
    retrieval.replace_document(document.id, chunks, embeddings)
    return parsed["num_pages"]


def _text_to_embed(chunk: Chunk) -> str:
    """Add the article title to the passages that continue it: it helps the search."""
    title = chunk.section_title
    if title and title.split(" › ")[0] not in chunk.chunk_text:
        return f"{title}\n{chunk.chunk_text}"
    return chunk.chunk_text


def recover_documents() -> None:
    """Fix, at startup, the statuses that no longer match reality."""
    for document in store.list_documents():
        if document.status == DocumentStatus.PROCESSING:
            store.update_document(
                document.id,
                status=DocumentStatus.FAILED,
                error_message="L'indexation a été interrompue par un redémarrage du backend.",
            )
        elif document.status == DocumentStatus.INDEXED and not retrieval.has_document(document.id):
            # The vector database was removed, or EMBEDDING_MODEL was changed
            store.update_document(document.id, status=DocumentStatus.UPLOADED)
