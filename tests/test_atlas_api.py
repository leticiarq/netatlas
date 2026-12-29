"""Atlas REST routes over the real app, in process, with no network sockets."""

import shutil
import socket
import time

import pytest
from atlas_pdf import write_pdf
from fastapi.testclient import TestClient as ASGITestClient

from netatlas import api
from netatlas.api_settings import Settings
from netatlas.atlas.documents import DocumentMeta, KnowledgeBase

SOCKET = socket.socket
TOKEN = "synthetic-test-value-" * 3
AUTH = {"Authorization": "Bearer " + TOKEN}
needs_poppler = pytest.mark.skipif(
    not (shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="Poppler (pdftotext/pdfinfo) não instalado",
)


@pytest.fixture
def settings(monkeypatch, tmp_path):
    def unix_only(family=socket.AF_INET, *args, **kwargs):
        if family != socket.AF_UNIX:
            pytest.fail("API test attempted network access")
        return SOCKET(family, *args, **kwargs)

    monkeypatch.setattr(socket, "socket", unix_only)
    monkeypatch.setattr(api.os, "geteuid", lambda: 1000)
    # No local model in these tests: chat tests inject a scripted fake.
    return Settings(
        state_dir=tmp_path / "state",
        token=TOKEN,
        requests_per_minute=600,
        atlas_ai_enabled=False,
    )


def make_client(settings):
    return ASGITestClient(
        api.create_app(settings), headers=AUTH, client=("127.0.0.1", 50000)
    )


@pytest.fixture
def client(settings):
    with make_client(settings) as client:
        yield client


def test_status_reports_builtin_content_indexed_at_startup(client):
    data = client.get("/api/v1/atlas/status").json()["data"]
    assert data["enabled"] is True
    assert data["knowledge"]["available"] is True
    assert data["knowledge"]["builtin"] > 100 and data["knowledge"]["imported"] == 0
    assert data["knowledge"]["chunks"] > 0


def test_query_mode_returns_locations_and_short_excerpts_not_text(client, settings):
    response = client.post(
        "/api/v1/atlas/knowledge/search", json={"question": "Como funciona o ARP?"}
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["mode"] == "consulta"
    first = data["results"][0]
    assert first["location"]["route"].startswith("#")
    assert "text" not in first
    assert sum(len(s["text"]) for s in first["excerpt"]) <= 300
    assert str(settings.knowledge_path) not in response.text
    tools = data["recommendations"]["tools"]
    assert tools[0]["route"] == "#devices"


@pytest.mark.parametrize(
    "body",
    [
        {"question": ""},
        {"question": "x" * 501},
        {"question": "ARP", "limit": 0},
        {"question": "ARP", "category": "../etc"},
        {"question": "ARP", "document_ids": ["../../x"]},
        {"question": "ARP", "unexpected": True},
    ],
)
def test_search_input_is_validated(client, body):
    response = client.post("/api/v1/atlas/knowledge/search", json=body)
    assert response.status_code == 422
    assert response.json() == {"error": "entrada inválida"}


def test_question_without_terms_is_explained(client):
    response = client.post(
        "/api/v1/atlas/knowledge/search", json={"question": "o que é?"}
    )
    assert response.status_code == 422
    assert "termos" in response.json()["error"]


def test_atlas_routes_require_authentication(settings):
    with make_client(settings) as client:
        response = client.get("/api/v1/atlas/status", headers={"Authorization": ""})
    assert response.status_code == 401


def test_document_ids_are_validated_before_lookup(client):
    assert client.get("/api/v1/atlas/knowledge/documents/..%2F..").status_code in (
        404,
        422,
    )
    assert client.get("/api/v1/atlas/knowledge/documents/XYZ").status_code == 422
    missing = client.get("/api/v1/atlas/knowledge/documents/" + "0" * 32)
    assert missing.status_code == 404


def test_builtin_content_cannot_be_removed_only_disabled(client):
    doc = client.get("/api/v1/atlas/knowledge/documents").json()["data"][0]
    base = f"/api/v1/atlas/knowledge/documents/{doc['id']}"
    assert client.post(base + "/remove", json={"confirm": True}).status_code == 409
    assert client.post(base + "/remove", json={"confirm": False}).status_code == 400
    toggled = client.put(base + "/enabled", json={"enabled": False})
    assert toggled.json()["data"]["enabled"] is False


def test_disabled_atlas_keeps_the_rest_of_netatlas_working(settings):
    with make_client(settings.model_copy(update={"atlas_enabled": False})) as client:
        status = client.get("/api/v1/atlas/status").json()["data"]
        assert status["enabled"] is False
        search = client.post("/api/v1/atlas/knowledge/search", json={"question": "ARP"})
        assert search.status_code == 503
        assert client.get("/api/v1/settings/server").status_code == 200
        assert (
            client.post(
                "/api/v1/addressing/subnet", json={"network": "192.0.2.0/24"}
            ).status_code
            == 200
        )


def test_unusable_knowledge_directory_does_not_block_startup(settings, tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    shared.chmod(0o755)
    with make_client(settings.model_copy(update={"knowledge_dir": shared})) as client:
        status = client.get("/api/v1/atlas/status").json()["data"]
        assert status["knowledge"]["available"] is False
        assert "0700" in status["knowledge"]["error"]
        assert str(shared) not in client.get("/api/v1/atlas/status").text
        assert client.get("/api/v1/settings/server").status_code == 200


def test_clear_index_requires_confirmation_and_rebuilds_builtin(client):
    path = "/api/v1/atlas/knowledge/index/clear"
    assert client.post(path, json={"confirm": False}).status_code == 400
    result = client.post(path, json={"confirm": True}).json()["data"]
    assert result["ok"] is True and result["chunks"] > 0
    assert client.get("/api/v1/atlas/knowledge/index/check").json()["data"]["ok"]


@needs_poppler
def test_reindex_runs_in_background_and_reports_progress(settings, tmp_path):
    kb = KnowledgeBase(settings.knowledge_path)
    pdf = write_pdf(tmp_path / "l.pdf", [["O protocolo ARP descobre enderecos MAC."]])
    doc_id, _ = kb.import_pdf(
        pdf, DocumentMeta("Livro", ("A",), None, "pt-BR", "livro", 90)
    )
    kb.process(doc_id)
    with make_client(settings) as client:
        started = client.post(f"/api/v1/atlas/knowledge/documents/{doc_id}/reindex")
        assert started.status_code == 202
        for _ in range(100):
            job = client.get("/api/v1/atlas/status").json()["data"]["job"]
            if not job["running"]:
                break
            time.sleep(0.02)
        assert job["error"] is None
        detail = client.get(f"/api/v1/atlas/knowledge/documents/{doc_id}").json()
        assert detail["data"]["document"]["status"] == "indexed"
        assert detail["data"]["pages"]["processed"] == 1
        removed = client.post(
            f"/api/v1/atlas/knowledge/documents/{doc_id}/remove",
            json={"confirm": True},
        )
        assert removed.json()["data"]["status"] == "removed"
    assert pdf.exists()


def test_background_job_refuses_while_heavy_work_runs(client):
    service = client.app.state.atlas
    doc = client.get("/api/v1/atlas/knowledge/documents").json()["data"][0]
    assert service.heavy.acquire(blocking=False)
    try:
        response = client.post(f"/api/v1/atlas/knowledge/documents/{doc['id']}/reindex")
    finally:
        service.heavy.release()
    assert response.status_code == 409
