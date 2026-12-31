import uuid

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.api.documents import get_document_or_404
from app.models.analysis import AnalysisResponse
from app.services.files import read_document
from app.services.qualification_service import QualificationService
from app.services.store import store

router = APIRouter()
qualification_service = QualificationService()


@router.post("/{document_id}", response_model=AnalysisResponse)
def analyze_contract(document_id: str):
    """Run the structured contract analysis, and keep its result."""
    text = read_document(get_document_or_404(document_id))["text"]

    logger.info(f"Analyzing document {document_id}")
    analysis = AnalysisResponse(
        analysis_id=str(uuid.uuid4()),
        document_id=document_id,
        status="completed",
        result=qualification_service.analyze_contract(text, document_id),
    )
    store.save_analysis(analysis)
    return analysis


@router.get("/{document_id}", response_model=AnalysisResponse)
def get_last_analysis(document_id: str):
    """Get the last analysis of a document."""
    get_document_or_404(document_id)
    analysis = store.get_analysis(document_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Ce document n'a pas encore été analysé")
    return analysis
