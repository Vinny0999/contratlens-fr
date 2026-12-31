from pathlib import Path
from typing import Dict

from app.core.config import settings
from app.core.errors import DocumentError
from app.models.document import DocumentResponse
from app.services.parser_service import ParserService


def document_path(document: DocumentResponse) -> Path:
    """Where the uploaded file is stored: its id, with the original extension."""
    return Path(settings.UPLOAD_DIR) / f"{document.id}{Path(document.filename).suffix.lower()}"


def read_document(document: DocumentResponse) -> Dict:
    """Parse the uploaded file, or raise a DocumentError."""
    path = document_path(document)
    if not path.is_file():
        raise DocumentError("Le fichier n'est plus sur le serveur. Téléversez-le à nouveau.")
    return ParserService.parse_document(str(path))
