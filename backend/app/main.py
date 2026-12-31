from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analysis, chat, documents, status, upload
from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import setup_logging
from app.services.indexing_service import recover_documents
from app.services.llm_service import llm

logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    recover_documents()
    error = llm.configuration_error()
    if error:
        logger.warning(f"Chat and analysis are unavailable: {error}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="French Contract Analysis Assistant with RAG",
    lifespan=lifespan,
)


@app.middleware("http")
async def handle_unexpected_errors(request: Request, call_next):
    """Must be added before CORSMiddleware, to be inside it.

    Without the CORS headers, browsers hide the answer from the site, which would then
    report the backend as offline.
    """
    try:
        return await call_next(request)
    except Exception:
        logger.exception(f"Unexpected error: {request.method} {request.url.path}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Erreur interne du backend. Consultez ses logs pour le détail."},
        )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, error: AppError):
    return JSONResponse(status_code=error.status_code, content={"detail": str(error)})


prefix = settings.API_V1_PREFIX
app.include_router(status.router, prefix=f"{prefix}/status", tags=["status"])
app.include_router(upload.router, prefix=f"{prefix}/documents", tags=["documents"])
app.include_router(documents.router, prefix=f"{prefix}/documents", tags=["documents"])
app.include_router(analysis.router, prefix=f"{prefix}/analysis", tags=["analysis"])
app.include_router(chat.router, prefix=f"{prefix}/chat", tags=["chat"])


@app.get("/")
async def root():
    return {"message": f"{settings.PROJECT_NAME} API", "version": app.version, "docs": "/docs"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
