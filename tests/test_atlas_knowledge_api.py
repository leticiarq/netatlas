"""Atlas Conhecimento over HTTP: structured answers with no model and no Ollama."""

from __future__ import annotations

import urllib.request

import pytest
from test_atlas_api import make_client, settings  # noqa: F401 - fixture
from test_atlas_semantic import FakeEmbedder

from netatlas import api
from netatlas.api_settings import Settings
from netatlas.atlas import semantic
from netatlas.atlas.semantic import SemanticSearch, index_embeddings


@pytest.fixture
def client(settings, monkeypatch):  # noqa: F811
    def refuse(*args, **kwargs):
        raise AssertionError("the Atlas Conhecimento must not open connections")

    monkeypatch.setattr(urllib.request, "build_opener", refuse)
    with make_client(settings) as found:
        yield found


def ask(client, question, **extra):
    return client.post(
        "/api/v1/atlas/knowledge/answer", json={"question": question, **extra}
    )


def with_semantic(client, **options):
    service = client.app.state.atlas
    embedder = FakeEmbedder()
    index_embeddings(service.kb, embedder)
    service.semantic = SemanticSearch(
        service.kb.directory, load=lambda: embedder, **options
    )
    return service.semantic


def test_text_generation_is_off_by_default(settings, monkeypatch):  # noqa: F811
    created = []
    monkeypatch.setattr(api, "OllamaClient", lambda **kw: created.append(kw))
    plain = Settings(state_dir=settings.state_dir, token=settings.token)
    assert plain.atlas_ai_enabled is False
    with make_client(plain) as client:
        status = client.get("/api/v1/atlas/status").json()["data"]
        assert client.app.state.atlas.client is None
    assert created == []
    assert status["ai"] == {"configured": False}


def test_structured_answer_without_any_model(client):
    response = ask(client, "Como funciona o DHCP?")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["mode"] == "conhecimento"
    assert data["answer"]["subject"]["route"] == "#learning/application/dhcp"
    assert data["results"] and "text" not in data["results"][0]
    assert data["retrieval"]["mode"] == "textual"
    assert "/home/" not in response.text and "sqlite3" not in response.text


def test_missing_embedding_model_falls_back_to_text(client):
    service = client.app.state.atlas
    service.semantic = SemanticSearch(service.kb.directory)
    data = ask(client, "O que é ARP?").json()["data"]
    assert data["answer"]["answered"]
    assert data["retrieval"]["mode"] == "textual"
    assert "netatlas knowledge embed" in data["retrieval"]["reason"]


def test_hybrid_search_is_used_when_available(client):
    finder = with_semantic(client)
    data = ask(client, "O que é ARP?").json()["data"]
    assert data["retrieval"]["mode"] == "hibrida"
    assert client.get("/api/v1/atlas/status").json()["data"]["semantic"]["loaded"]
    finder.release()
    assert finder.loaded is False


def test_low_memory_keeps_the_text_search(client):
    finder = with_semantic(client, memory=lambda: semantic.MIN_FREE_MB - 1)
    data = ask(client, "O que é ARP?").json()["data"]
    assert data["answer"]["answered"] and finder.loaded is False
    assert "memória" in data["retrieval"]["reason"]


def test_a_failure_in_the_semantic_search_is_not_fatal(client):
    finder = with_semantic(client)

    def broken():
        raise RuntimeError("interno")

    finder._load = broken
    data = ask(client, "O que é ARP?").json()["data"]
    assert data["retrieval"] | {"seconds": 0} == {
        "mode": "textual",
        "reason": "falha na busca semântica",
        "seconds": 0,
    }


def test_the_idle_model_is_released(client):
    import time

    finder = with_semantic(client, idle_seconds=0.05)
    ask(client, "O que é ARP?")
    deadline = time.monotonic() + 3
    while finder.loaded and time.monotonic() < deadline:
        time.sleep(0.02)
    assert finder.loaded is False


def test_page_and_diagnostic_give_the_subject(client):
    page = ask(client, "Explique este conteúdo.", content="#protocols/arp")
    assert page.json()["data"]["answer"]["subject"]["route"] == "#protocols/arp"
    diagnostic = {"kind": "ping", "data": {"packet_loss_percent": 10}}
    data = ask(client, "Explique o resultado.", diagnostic=diagnostic).json()["data"]
    assert data["answer"]["category"] == "interpretacao"
    assert data["answer"]["subject"]


@pytest.mark.parametrize(
    "body",
    [
        {"question": ""},
        {"question": "x" * 501},
        {"question": "ARP", "content": "#learning/inexistente"},
        {"question": "ARP", "model": "outro"},
        {"question": "ARP\u0000"},
    ],
)
def test_invalid_input_is_rejected(client, body):
    assert client.post("/api/v1/atlas/knowledge/answer", json=body).status_code == 422


def test_the_answer_requires_the_token(client):
    response = client.post(
        "/api/v1/atlas/knowledge/answer",
        json={"question": "ARP"},
        headers={"Authorization": "Bearer errado"},
    )
    assert response.status_code == 401
