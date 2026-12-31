from typing import Optional
from pydantic import BaseModel


class Chunk(BaseModel):
    id: str
    document_id: str
    document_name: Optional[str] = None
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    chunk_text: str


class ChunkWithScore(BaseModel):
    chunk: Chunk
    score: float


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    excerpt: str
    relevance_score: float
