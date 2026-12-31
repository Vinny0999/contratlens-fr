import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from loguru import logger

from app.core.config import settings
from app.models.document import DocumentResponse
from app.services.files import document_path
from app.services.store import store

router = APIRouter()

READ_SIZE = 1024 * 1024


@router.post("/upload", response_model=DocumentResponse)
def upload_document(file: UploadFile = File(...)):
    """Upload a contract document (PDF or DOCX)."""
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in settings.ALLOWED_EXTENSIONS:
        allowed = ", ".join(ext.upper() for ext in settings.ALLOWED_EXTENSIONS)
        raise HTTPException(status_code=400, detail=f"Format non pris en charge. Formats acceptés : {allowed}")

    document = DocumentResponse(id=str(uuid.uuid4()), filename=filename)
    path = document_path(document)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        _save(file, path)
        store.save_document(document)
    except HTTPException:
        path.unlink(missing_ok=True)
        raise
    except Exception as e:
        path.unlink(missing_ok=True)
        logger.exception("Error uploading document")
        raise HTTPException(status_code=500, detail="Erreur lors de l'enregistrement du document") from e

    logger.info(f"Uploaded document {document.id}")
    return document


def _save(file: UploadFile, path: Path) -> None:
    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    size = 0
    with path.open("wb") as output:
        while data := file.file.read(READ_SIZE):
            size += len(data)
            if size > max_size:
                raise HTTPException(
                    status_code=413,
                    detail=f"Fichier trop volumineux. Taille maximale : {settings.MAX_UPLOAD_SIZE_MB} Mo",
                )
            output.write(data)
    if size == 0:
        raise HTTPException(status_code=400, detail="Le fichier est vide")
