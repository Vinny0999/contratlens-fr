import json

import pytest

from app.core.config import settings
from app.core.errors import EmbeddingError
from app.models.document import DocumentStatus
from app.services.embed_service import EmbeddingService
from app.services.indexing_service import recover_documents
from app.services.llm_service import llm
from app.services.retrieval_service import retrieval
from app.services.store import Store, store

ANALYSIS = {
    "summary": "Prestations informatiques.",
    "contract_type": "contrat privé",
    "scope_of_work": None,
    "needs": [{"category": "IT", "description": "Audit", "mandatory": "oui"}],
    "deliverables": [{"name": "Audit", "description": None, "quantity": 1}, "malformed"],
    "risks": [{"type": "pénalité", "description": "Retard", "severity": "Élevée"}],
    "mandatory_requirements": [{"name": "Attestation d'assurance"}],
    "missing_information": ["Juridiction", {"name": "Plafond", "detail": "absent"}],
}


def test_upload_index_and_chat(client, indexed_document, fake_llm):
    assert indexed_document["status"] == "indexed"
    assert indexed_document["num_pages"] is None  # Unknown for a DOCX

    response = client.post(
        f"/api/v1/chat/{indexed_document['id']}",
        json={
            "question": "Quelles sont les pénalités de retard ?",
            "conversation_history": [
                {"role": "user", "content": "Bonjour"},
                {"role": "assistant", "content": "Bonjour !"},
            ],
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert body["answer"] == "Réponse [Source 1]"
    assert body["citations"][0]["document_name"] == "contract-1.docx"
    assert "PÉNALITÉS" in " ".join(c["section_title"] for c in body["citations"])

    messages = fake_llm.calls[0]["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert "retard" in messages[-1]["content"]


def test_knowledge_base_searches_every_document(client, upload, fake_llm):
    for name in ("contract-2.docx", "contract-3.docx"):
        client.post(f"/api/v1/documents/{upload(name).json()['id']}/index")
    for question, expected in (
        ("Fourniture de chaises ergonomiques et de bureaux modulables ?", "contract-2.docx"),
        ("Technologies supportées : Windows Server, Linux Ubuntu ?", "contract-3.docx"),
    ):
        body = client.post("/api/v1/chat/kb", json={"question": question}).json()
        assert expected in {citation["document_name"] for citation in body["citations"]}


def test_feedback_is_not_taken_for_a_document(client):
    response = client.post("/api/v1/chat/feedback", json={"answer_id": "x", "rating": 5, "is_helpful": True})
    assert response.json()["status"] == "feedback_received"


def test_analysis_is_extracted_and_kept(client, indexed_document, fake_llm):
    url = f"/api/v1/analysis/{indexed_document['id']}"
    assert client.get(url).status_code == 404

    fake_llm.reply = json.dumps(ANALYSIS)
    result = client.post(url).json()["result"]
    assert result["deliverables"] == [{"name": "Audit", "description": "", "deadline": None, "quantity": "1"}]
    assert result["risks"][0]["severity"] == "high"
    assert result["needs"][0]["mandatory"] is True
    assert result["missing_information"] == ["Juridiction", "Plafond - absent"]
    assert result["mandatory_requirements"][0]["name"] == "Attestation d'assurance"
    assert result["truncated"] is False
    assert "102 000 €" in fake_llm.calls[0]["messages"][0]["content"]  # The contract itself was sent
    assert client.get(url).json()["result"] == result


@pytest.mark.parametrize("limit, expected", [(0, 1), (2, 3), (10, 5)])
def test_history_sent_to_the_llm_is_limited(client, indexed_document, fake_llm, monkeypatch, limit, expected):
    monkeypatch.setattr(settings, "CHAT_HISTORY_MESSAGES", limit)
    history = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}] * 2
    client.post(
        f"/api/v1/chat/{indexed_document['id']}",
        json={"question": "Quel est le prix du contrat ?", "conversation_history": history},
    )
    assert len(fake_llm.calls[0]["messages"]) == expected


def test_long_documents_are_stored_in_batches(client, upload, monkeypatch):
    client.post("/api/v1/chat/kb", json={"question": "a"})  # Opens the database
    monkeypatch.setattr(retrieval, "_max_batch_size", 4)
    document_id = upload().json()["id"]
    client.post(f"/api/v1/documents/{document_id}/index")
    stored = retrieval._get_collection().get(where={"document_id": document_id})
    assert len(stored["ids"]) == 15


def test_embedding_model_failure_is_explained(client, upload, monkeypatch):
    def fail(self, texts):
        raise EmbeddingError("Modèle indisponible")

    monkeypatch.setattr(EmbeddingService, "embed_passages", fail)
    document_id = upload().json()["id"]
    client.post(f"/api/v1/documents/{document_id}/index")
    assert client.get(f"/api/v1/documents/{document_id}").json()["error_message"] == "Modèle indisponible"


def test_unexpected_errors_reach_the_site(client, monkeypatch):
    monkeypatch.setattr(store, "list_documents", lambda: 1 / 0)
    response = client.get("/api/v1/documents", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 500
    assert "Erreur interne" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_without_api_key_only_the_llm_features_fail(client, indexed_document):
    status = client.get("/api/v1/status").json()
    assert status["llm"]["configured"] is False
    for url in (f"/api/v1/chat/{indexed_document['id']}", f"/api/v1/analysis/{indexed_document['id']}"):
        response = client.post(url, json={"question": "Quel est le prix du contrat ?"})
        assert response.status_code == 503
        assert "GOOGLE_API_KEY" in response.json()["detail"]


def test_llm_errors_do_not_leak_details(client, indexed_document, fake_llm):
    fake_llm.reply = RuntimeError("invalid key AIza-secret")
    response = client.post(f"/api/v1/chat/{indexed_document['id']}", json={"question": "Quel est le prix ?"})
    assert response.status_code == 502
    assert "secret" not in response.text


def test_status_never_contains_the_api_key(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_API_KEY", "very-secret-key")
    response = client.get("/api/v1/status")
    assert response.json()["llm"]["configured"] is True
    assert "very-secret-key" not in response.text


@pytest.mark.parametrize(
    "name, content, code",
    [("notes.txt", b"abc", 400), ("vide.pdf", b"", 400), ("gros.pdf", b"x" * (1024 * 1024 + 1), 413)],
)
def test_rejected_uploads(client, upload, name, content, code):
    before = len(client.get("/api/v1/documents").json())
    assert upload(name, content).status_code == code
    assert len(client.get("/api/v1/documents").json()) == before


def test_unreadable_document_fails_with_a_message_and_can_be_retried(client, upload):
    document_id = upload("faux.pdf", b"this is not a pdf").json()["id"]
    for _ in range(2):
        response = client.post(f"/api/v1/documents/{document_id}/index")
        assert response.json()["status"] == "indexing_started"
        document = client.get(f"/api/v1/documents/{document_id}").json()
        assert document["status"] == "failed"
        assert document["error_message"]


def test_chat_requires_an_indexed_document(client, upload):
    assert client.post("/api/v1/chat/unknown", json={"question": "a"}).status_code == 404
    document_id = upload().json()["id"]
    assert client.post(f"/api/v1/chat/{document_id}", json={"question": "a"}).status_code == 409


def test_documents_survive_a_restart(client, indexed_document, upload):
    interrupted = upload().json()["id"]
    store.update_document(interrupted, status=DocumentStatus.PROCESSING)
    recover_documents()

    reopened = Store(settings.DATABASE_PATH)
    assert reopened.get_document(indexed_document["id"]).status == "indexed"
    assert reopened.get_document(interrupted).status == "failed"


def test_cors_only_allows_configured_origins(client):
    def allowed(origin):
        return client.get("/health", headers={"Origin": origin}).headers.get("access-control-allow-origin")

    assert allowed("http://localhost:5173") == "http://localhost:5173"
    assert allowed("https://evil.example.com") is None


def test_unknown_provider_is_reported(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "autre")
    assert "autre" in llm.configuration_error()
    assert client.get("/api/v1/status").status_code == 200
