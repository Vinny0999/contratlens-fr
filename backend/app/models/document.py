from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentResponse(BaseModel):
    id: str
    filename: str
    doc_type: str = "contract"
    status: DocumentStatus = DocumentStatus.UPLOADED
    upload_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    num_pages: Optional[int] = None
    error_message: Optional[str] = None
