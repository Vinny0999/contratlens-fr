import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.api.documents import get_document_or_404
from app.core.config import settings
from app.models.chat import ChatRequest, ChatResponse, FeedbackRequest
from app.models.chunk import Citation
from app.models.document import DocumentStatus
from app.services.embed_service import embedder
from app.services.llm_service import llm
from app.services.retrieval_service import retrieval
from app.services.store import store

router = APIRouter()

EXCERPT_LENGTH = 200


# /kb and /feedback must stay before /{document_id}, which would match them too
@router.post("/kb", response_model=ChatResponse)
def chat_with_knowledge_base(request: ChatRequest):
    """Ask questions across all indexed documents."""
    return _answer(request)


@router.post("/feedback")
def submit_feedback(feedback: FeedbackRequest):
    """Submit feedback on an answer."""
    logger.info(f"Feedback received for answer {feedback.answer_id}: {feedback.rating}")
    return {"status": "feedback_received", "answer_id": feedback.answer_id}


@router.post("/{document_id}", response_model=ChatResponse)
def chat_with_document(document_id: str, request: ChatRequest):
    """Ask questions about a specific document."""
    document = get_document_or_404(document_id)
    if document.status != DocumentStatus.INDEXED:
        raise HTTPException(status_code=409, detail="Ce document doit d'abord être indexé")
    return _answer(request, document_id)


def _answer(request: ChatRequest, document_id: Optional[str] = None) -> ChatResponse:
    passages = retrieval.retrieve(embedder.embed_query(request.question), document_id)
    if not passages:
        return ChatResponse(
            answer="Je ne trouve pas d'information pertinente pour répondre à cette question.",
            citations=[],
            confidence=0.0,
            answer_id=str(uuid.uuid4()),
        )

    for passage in passages:
        document = store.get_document(passage.chunk.document_id)
        passage.chunk.document_name = document.filename if document else None

    history = request.conversation_history
    history = history[max(0, len(history) - settings.CHAT_HISTORY_MESSAGES):]
    # Conversations sent to an LLM have to start with a message from the user
    while history and history[0].role != "user":
        history = history[1:]

    answer = llm.generate_answer(
        request.question, passages, [message.model_dump() for message in history]
    )
    return ChatResponse(
        answer=answer,
        citations=[
            Citation(
                document_id=passage.chunk.document_id,
                document_name=passage.chunk.document_name or passage.chunk.document_id,
                page_number=passage.chunk.page_number,
                section_title=passage.chunk.section_title,
                excerpt=_excerpt(passage.chunk.chunk_text),
                relevance_score=passage.score,
            )
            for passage in passages
        ],
        confidence=sum(passage.score for passage in passages) / len(passages),
        answer_id=str(uuid.uuid4()),
    )


def _excerpt(text: str) -> str:
    return text if len(text) <= EXCERPT_LENGTH else text[:EXCERPT_LENGTH].rstrip() + "…"
