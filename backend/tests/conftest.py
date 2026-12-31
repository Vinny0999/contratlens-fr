import os
import tempfile

# Set before the app is imported. Environment variables win over backend/.env, so the
# tests never touch real data nor use a real API key.
_data = tempfile.mkdtemp(prefix="contratlens-tests-")
os.environ.update(
    UPLOAD_DIR=f"{_data}/raw",
    DATABASE_PATH=f"{_data}/contratlens.db",
    CHROMA_PERSIST_DIRECTORY=f"{_data}/vectordb",
    LOG_FILE="",
    LLM_PROVIDER="google",
    GOOGLE_API_KEY="",
    OPENAI_API_KEY="",
    ANTHROPIC_API_KEY="",
    MAX_UPLOAD_SIZE_MB="1",
    MIN_RELEVANCE_SCORE="0.1",
    CORS_ORIGINS="http://localhost:5173",
)

import re
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.embed_service import EmbeddingService
from app.services.llm_service import llm

DEMO_DOCUMENTS = Path(__file__).resolve().parents[2] / "demo-documents"


def fake_embedding(text):
    """Bag of words: texts that share words are close. Replaces the real, heavy model."""
    vector = [0.001] * 512
    for word in re.findall(r"\w{4,}", text.lower()):
        vector[zlib.crc32(word.encode()) % 512] += 1.0
    return vector


@pytest.fixture(autouse=True)
def fake_embedder(monkeypatch):
    monkeypatch.setattr(EmbeddingService, "embed_query", lambda self, text: fake_embedding(text))
    monkeypatch.setattr(
        EmbeddingService, "embed_passages", lambda self, texts: [fake_embedding(t) for t in texts]
    )


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_llm(monkeypatch):
    """Configure a provider whose calls are recorded, and answered with `reply`."""

    class Recorder:
        reply = "Réponse [Source 1]"
        calls = []

    recorder = Recorder()
    recorder.calls = []

    def call(system, messages, json_output):
        recorder.calls.append({"system": system, "messages": messages, "json": json_output})
        if isinstance(recorder.reply, Exception):
            raise recorder.reply
        return recorder.reply

    monkeypatch.setattr(settings, "GOOGLE_API_KEY", "test")
    monkeypatch.setattr(llm, "_call_google", call)
    return recorder


@pytest.fixture
def upload(client):
    def _upload(name="contract-1.docx", content=None):
        data = content if content is not None else (DEMO_DOCUMENTS / name).read_bytes()
        return client.post("/api/v1/documents/upload", files={"file": (name, data)})

    return _upload


@pytest.fixture
def indexed_document(client, upload):
    document_id = upload().json()["id"]
    client.post(f"/api/v1/documents/{document_id}/index")
    return client.get(f"/api/v1/documents/{document_id}").json()
