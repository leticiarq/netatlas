"""Semantic search with a scripted embedder: no model, numpy or ONNX needed."""

import math

import pytest
from test_atlas_retrieval import BOOK, NOTES, add_doc, build_kb

from netatlas.atlas import semantic
from netatlas.atlas.retrieval import SearchFilters, search
from netatlas.atlas.semantic import (
    SemanticIndex,
    SemanticUnavailable,
    hybrid_search,
    index_embeddings,
)


class FakeEmbedder:
    """Unit vectors on hand-made axes: texts about one subject point the same way."""

    model_id = "fake"
    AXES = (
        ("fluxo", "receptor", "acompanhar"),
        ("dns", "nome", "site"),
        ("rota", "roteador", "caminho"),
    )

    def __init__(self):
        self.calls = []

    def encode(self, text):
        self.calls.append(text)
        low = text.lower()
        raw = [0.05 + sum(low.count(w) for w in axis) for axis in self.AXES]
        norm = math.sqrt(sum(x * x for x in raw))
        return [x / norm for x in raw]


@pytest.fixture
def kb(tmp_path):
    return build_kb(tmp_path)


@pytest.fixture
def indexed(kb):
    embedder = FakeEmbedder()
    index_embeddings(kb, embedder)
    return kb, embedder


def test_indexing_reuses_vectors_and_embeds_only_new_text(indexed):
    kb, embedder = indexed
    first = len(embedder.calls)
    assert first > 0
    again = index_embeddings(kb, embedder)
    assert len(embedder.calls) == first
    assert again["embedded"] == 0 and again["reused"] == first
    add_doc(kb, "c" * 32, "Outro", [{"text": "Rota nova escolhida pelo roteador."}])
    added = index_embeddings(kb, embedder)
    assert added["embedded"] == 1 and added["reused"] == first


def test_interrupted_indexing_keeps_its_checkpoints(kb):
    from threading import Event

    embedder, cancel = FakeEmbedder(), Event()
    result = index_embeddings(
        kb, embedder, batch=1, cancel=cancel, progress=lambda *_: cancel.set()
    )
    assert result["embedded"] == 1 and result["pending"] > 0
    resumed = index_embeddings(kb, embedder)
    assert resumed["reused"] == 1 and resumed["pending"] == 0


def test_vectors_of_a_removed_document_are_deleted(indexed):
    kb, embedder = indexed
    before = semantic.coverage(kb, embedder.model_id)
    kb.remove(BOOK)
    with kb._connect() as db:
        left = db.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
    assert 0 < left < before["embedded"]


def test_paraphrase_without_shared_terms_is_found(kb):
    add_doc(
        kb,
        "d" * 32,
        "Transporte",
        [{"heading": "Controle de fluxo", "text": "O controle de fluxo usa rwnd."}],
    )
    embedder = FakeEmbedder()
    index_embeddings(kb, embedder)
    question = "quem recebe consegue acompanhar?"
    assert all(h.document_id != "d" * 32 for h in search(kb, question))
    index = SemanticIndex(embedder.model_id)
    hits = hybrid_search(kb, question, index, embedder)
    assert hits[0].document_id == "d" * 32
    assert hits[0].excerpt and hits[0].similarity > semantic.MIN_SIMILARITY


def test_filters_and_disabled_documents_apply_to_semantic_results(indexed):
    kb, embedder = indexed
    index = SemanticIndex(embedder.model_id)
    only_notes = hybrid_search(
        kb,
        "acompanhar o receptor",
        index,
        embedder,
        filters=SearchFilters(document_ids=[NOTES]),
    )
    assert {h.document_id for h in only_notes} <= {NOTES}
    kb.set_enabled(BOOK, False)
    hits = hybrid_search(kb, "acompanhar o receptor", index, embedder)
    assert all(h.document_id != BOOK for h in hits)


def test_index_refreshes_after_new_content(indexed):
    kb, embedder = indexed
    index = SemanticIndex(embedder.model_id)
    hybrid_search(kb, "rota", index, embedder)
    add_doc(kb, "e" * 32, "Rotas", [{"text": "caminho caminho caminho caminho"}])
    index_embeddings(kb, embedder)
    hits = hybrid_search(kb, "por qual percurso? caminho", index, embedder)
    assert "e" * 32 in {h.document_id for h in hits}


def test_missing_model_or_dependencies_are_reported(tmp_path, monkeypatch):
    # Independent of the machine: CI installs neither the extra nor the model.
    monkeypatch.setattr(semantic, "_missing_dependency", lambda: None)
    monkeypatch.setattr(semantic, "_has_avx2", lambda: True)
    status = semantic.status(tmp_path)
    assert status["available"] is False and "modelo" in status["reason"]
    monkeypatch.setattr(semantic, "_missing_dependency", lambda: "onnxruntime")
    assert "netatlas[semantic]" in semantic.status(tmp_path)["reason"]
    monkeypatch.setattr(semantic, "_missing_dependency", lambda: None)
    monkeypatch.setattr(semantic, "_has_avx2", lambda: False)
    assert "AVX2" in semantic.status(tmp_path)["reason"]
    with pytest.raises(SemanticUnavailable):
        semantic.Embedder(tmp_path)


def test_a_model_file_with_another_checksum_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic, "_missing_dependency", lambda: None)
    monkeypatch.setattr(semantic, "_has_avx2", lambda: True)
    folder = semantic.model_directory(tmp_path)
    folder.mkdir(parents=True)
    for name in semantic.MODEL_FILES:
        (folder / name).write_bytes(b"trocado")
    with pytest.raises(SemanticUnavailable, match="checksum"):
        semantic.Embedder(tmp_path)


def test_book_and_netatlas_are_ranked_within_their_own_scale(indexed):
    """Short NetAtlas texts score higher; they must not crowd out the book."""
    base, embedder = indexed
    hits = semantic.semantic_search(
        base,
        "receptor sem acompanhar o fluxo",
        SemanticIndex("fake"),
        embedder,
        limit=1,
    )
    per_origin: dict[str, int] = {}
    for hit in hits:
        per_origin[hit.origin] = per_origin.get(hit.origin, 0) + 1
    assert hits and all(count == 1 for count in per_origin.values())


def test_the_three_searches_are_compared_by_the_same_measure(indexed, monkeypatch):
    from types import SimpleNamespace

    from netatlas.atlas import evaluation
    from netatlas.atlas.evaluation import Question, compare_modes

    monkeypatch.setattr(
        evaluation, "SETS", {"curta": (Question("handshake TCP", ("9.9",)),)}
    )
    monkeypatch.setattr(evaluation, "OFF_TOPIC", ("receita de bolo",))
    base, _ = indexed
    finder = SimpleNamespace(index=SemanticIndex("fake"), embedder=FakeEmbedder)
    report = compare_modes(base, "livro-ausente", finder)
    for mode in ("textual", "semantica", "hibrida"):
        assert report["summary"][f"total/{mode}"]["questions"] == 1
        assert report["summary"][f"total/{mode}"]["found"] == 0
    assert "text" not in report["questions"][0]  # metadata only
