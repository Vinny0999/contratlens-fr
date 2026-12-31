from fastapi import APIRouter

from app.core.config import settings
from app.services.llm_service import llm

router = APIRouter()


@router.get("")
def get_status():
    """What the frontend needs to know about this backend. Never includes API keys."""
    error = llm.configuration_error()
    return {
        "llm": {
            "provider": llm.provider,
            "model": llm.model,
            "configured": error is None,
            "error": error,
        },
        "upload": {
            "max_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "allowed_extensions": settings.ALLOWED_EXTENSIONS,
        },
    }
