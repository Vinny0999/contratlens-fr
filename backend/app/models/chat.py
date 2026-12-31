from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from app.models.chunk import Citation


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_history: List[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float
    answer_id: str


class FeedbackRequest(BaseModel):
    answer_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None
    is_helpful: bool
