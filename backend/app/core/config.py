from pathlib import Path
from typing import Annotated, List

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# The backend/ folder. Relative paths in the settings are resolved from here, so
# the app behaves the same whatever directory it is started from.
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings, read from environment variables or backend/.env.

    Every value here is only a default: see backend/.env.example.
    """

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # API
    PROJECT_NAME: str = "ContratLens FR"
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DEBUG: bool = False
    LOG_FILE: str = "logs/app.log"  # Empty: log to the console only

    # LLM
    LLM_PROVIDER: str = "google"  # "google", "openai", "anthropic" or "ollama"
    LLM_TIMEOUT_SECONDS: int = 120

    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-3.8-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5.6-terra"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-haiku-5-5"
    ANTHROPIC_MAX_TOKENS: int = 16000
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    OLLAMA_NUM_CTX: int = 16384

    # Embeddings (run locally, no API key)
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"

    # Storage
    CHROMA_PERSIST_DIRECTORY: str = "../data/vectordb"
    UPLOAD_DIR: str = "../data/raw"
    DATABASE_PATH: str = "../data/processed/contratlens.db"

    # Uploads
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: Annotated[List[str], NoDecode] = ["pdf", "docx"]

    # RAG
    CHUNK_SIZE: int = 120  # words
    CHUNK_OVERLAP: int = 24  # words
    TOP_K_RETRIEVAL: int = 5
    MIN_RELEVANCE_SCORE: float = 0.75  # Depends on EMBEDDING_MODEL: E5 scores are all high
    CHAT_HISTORY_MESSAGES: int = 10
    ANALYSIS_MAX_CHARS: int = 100_000

    # CORS: addresses of the frontends allowed to call this API
    CORS_ORIGINS: Annotated[List[str], NoDecode] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]
    CORS_ORIGIN_REGEX: str = ""

    @field_validator("ALLOWED_EXTENSIONS", "CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_list(cls, value):
        """Accept both `a,b` and `["a","b"]`."""
        if isinstance(value, str):
            value = value.strip().strip("[]").split(",")
            value = [item.strip().strip("\"'") for item in value]
        return [item for item in value if item]

    @field_validator("ALLOWED_EXTENSIONS")
    @classmethod
    def _normalize_extensions(cls, value):
        return [ext.lower().lstrip(".") for ext in value]

    @field_validator("CORS_ORIGINS")
    @classmethod
    def _normalize_origins(cls, value):
        # Browsers send the Origin header without a trailing slash
        return [origin.rstrip("/") for origin in value]

    @field_validator("GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")
    @classmethod
    def _strip_key(cls, value):
        # A space or a line break copied with the key would make every call fail
        return value.strip()

    @field_validator("LLM_PROVIDER")
    @classmethod
    def _normalize_provider(cls, value):
        return value.strip().lower()

    @field_validator("CHROMA_PERSIST_DIRECTORY", "UPLOAD_DIR", "DATABASE_PATH", "LOG_FILE")
    @classmethod
    def _resolve_path(cls, value):
        return str((BASE_DIR / value).resolve()) if value else value


settings = Settings()
