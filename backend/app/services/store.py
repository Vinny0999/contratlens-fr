import sqlite3
import threading
from pathlib import Path
from typing import List, Optional

from app.core.config import settings
from app.models.analysis import AnalysisResponse
from app.models.document import DocumentResponse


class Store:
    """Documents and analyses, kept in SQLite so they survive a restart."""

    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        with self._lock, self._db:
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS documents "
                "(id TEXT PRIMARY KEY, upload_date TEXT NOT NULL, data TEXT NOT NULL)"
            )
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS analyses (document_id TEXT PRIMARY KEY, data TEXT NOT NULL)"
            )

    def save_document(self, document: DocumentResponse) -> None:
        with self._lock, self._db:
            self._save_document(document)

    def _save_document(self, document: DocumentResponse) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO documents (id, upload_date, data) VALUES (?, ?, ?)",
            (document.id, document.upload_date.isoformat(), document.model_dump_json()),
        )

    def get_document(self, document_id: str) -> Optional[DocumentResponse]:
        with self._lock:
            return self._get_document(document_id)

    def _get_document(self, document_id: str) -> Optional[DocumentResponse]:
        row = self._db.execute("SELECT data FROM documents WHERE id = ?", (document_id,)).fetchone()
        return DocumentResponse.model_validate_json(row[0]) if row else None

    def update_document(self, document_id: str, **changes) -> Optional[DocumentResponse]:
        with self._lock, self._db:
            document = self._get_document(document_id)
            if document is None:
                return None
            document = document.model_copy(update=changes)
            self._save_document(document)
            return document

    def list_documents(self) -> List[DocumentResponse]:
        """All documents, most recent first."""
        with self._lock:
            rows = self._db.execute("SELECT data FROM documents ORDER BY upload_date DESC").fetchall()
        return [DocumentResponse.model_validate_json(row[0]) for row in rows]

    def save_analysis(self, analysis: AnalysisResponse) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO analyses (document_id, data) VALUES (?, ?)",
                (analysis.document_id, analysis.model_dump_json()),
            )

    def get_analysis(self, document_id: str) -> Optional[AnalysisResponse]:
        with self._lock:
            row = self._db.execute(
                "SELECT data FROM analyses WHERE document_id = ?", (document_id,)
            ).fetchone()
        return AnalysisResponse.model_validate_json(row[0]) if row else None


store = Store(settings.DATABASE_PATH)
