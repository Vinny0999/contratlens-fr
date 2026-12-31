import threading
from typing import List

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.models.document import DocumentResponse, DocumentStatus
from app.services.indexing_service import index_document
from app.services.store import store

router = APIRouter()
_indexing_lock = threading.Lock()


def get_document_or_404(document_id: str) -> DocumentResponse:
    document = store.get_document(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document introuvable")
    return document


@router.get("", response_model=List[DocumentResponse])
def list_documents():
    """List all uploaded documents, most recent first."""
    return store.list_documents()


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str):
    """Get document details by ID."""
    return get_document_or_404(document_id)


@router.post("/{document_id}/index")
def start_indexing(document_id: str, background_tasks: BackgroundTasks):
    """Parse, chunk, and index a document into the vector database."""
    # Two simultaneous requests must not index the same document twice
    with _indexing_lock:
        document = get_document_or_404(document_id)
        if document.status == DocumentStatus.INDEXED:
            return {"document_id": document_id, "status": "already_indexed"}
        if document.status == DocumentStatus.PROCESSING:
            return {"document_id": document_id, "status": "already_processing"}
        store.update_document(document_id, status=DocumentStatus.PROCESSING, error_message=None)

    background_tasks.add_task(index_document, document_id)
    return {"document_id": document_id, "status": "indexing_started"}
