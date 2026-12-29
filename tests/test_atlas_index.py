import shutil
from pathlib import Path

import pytest
from atlas_pdf import write_pdf

from netatlas.atlas import extract, store
from netatlas.atlas.documents import DocumentMeta, KnowledgeBase

needs_poppler = pytest.mark.skipif(
    not (shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="Poppler (pdftotext/pdfinfo) não instalado",
)
META = DocumentMeta("Livro sintético", ("Autora",), "1ª", "pt-BR", "livro", 90)
TEXT = [
    [
        "3.5 Transporte orientado para conexao: TCP",
        "O controle de fluxo usa a janela de recepcao anunciada pelo destinatario.",
        "Assim o remetente nao satura o buffer do receptor em nenhum momento.",
    ],
    [
        "3.6 Principios de controle de congestionamento",
        "A janela de congestionamento limita os dados em transito na rede.",
        "Perdas e atrasos crescentes indicam congestionamento nos roteadores.",
    ],
]


def fts(kb: KnowledgeBase, query: str) -> list[int]:
    with kb._connect() as db:
        rows = db.execute(
            "SELECT c.page_start FROM chunks_fts f JOIN chunks c ON c.id = f.rowid "
            "WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts)",
            (query,),
        ).fetchall()
    return [row[0] for row in rows]


@pytest.fixture
def indexed(tmp_path: Path) -> tuple[KnowledgeBase, str]:
    kb = KnowledgeBase(tmp_path / "kb")
    doc_id, _ = kb.import_pdf(write_pdf(tmp_path / "l.pdf", TEXT), META)
    kb.process(doc_id)
    return kb, doc_id


def test_fts5_is_available_in_this_sqlite():
    assert store.fts5_available()


@needs_poppler
def test_processing_ends_indexed_with_searchable_chunks(indexed):
    kb, doc_id = indexed
    doc = kb.get(doc_id)
    assert doc["status"] == "indexed" and doc["phase"] is None
    assert doc["chunk_count"] >= 2
    assert doc["indexed_at"] is not None
    assert fts(kb, "congestionamento")[0] == 2
    # remove_diacritics: an unaccented query matches accented text and back.
    assert fts(kb, "recepção") == fts(kb, "recepcao")


@needs_poppler
def test_chunks_keep_structure_and_page_metadata(indexed):
    kb, doc_id = indexed
    chunks = kb.chunks(doc_id)
    sections = {c["section"] for c in chunks}
    assert {"3.5", "3.6"} <= sections
    assert all(c["page_start"] in (1, 2) for c in chunks)
    assert all(c["printed_start"] is None for c in chunks)  # no evidence


@needs_poppler
def test_reindex_rebuilds_chunks_without_extracting_again(indexed, monkeypatch):
    kb, doc_id = indexed
    monkeypatch.setattr(
        extract, "page_text", lambda *a, **k: pytest.fail("não deveria extrair")
    )
    before = kb.get(doc_id)["chunk_count"]
    kb.reindex(doc_id)
    assert kb.get(doc_id)["chunk_count"] == before
    assert fts(kb, "congestionamento")


@needs_poppler
def test_reindex_recomputes_printed_pages_from_stored_readings(indexed):
    kb, doc_id = indexed
    with kb._connect() as db:
        db.executemany(
            "UPDATE pages SET ocr_candidate=? WHERE document_id=? AND page=?",
            [(11, doc_id, 1), (12, doc_id, 2)],
        )
    kb.reindex(doc_id)
    assert [(p["page"], p["printed_page"]) for p in kb.pages(doc_id)] == [
        (1, 11),
        (2, 12),
    ]
    assert {c["printed_source"] for c in kb.chunks(doc_id)} == {"verified"}


@needs_poppler
def test_remove_deletes_chunks_and_fts_rows(indexed):
    kb, doc_id = indexed
    kb.remove(doc_id)
    assert kb.chunks(doc_id) == []
    assert fts(kb, "congestionamento") == []
    assert kb.check_index() == {"ok": True, "chunks": 0}


@needs_poppler
def test_clear_index_keeps_pages_and_marks_documents_for_reindex(indexed):
    kb, doc_id = indexed
    kb.clear_index()
    assert fts(kb, "janela") == []
    doc = kb.get(doc_id)
    assert doc["status"] == "pending" and doc["phase"] == "index"
    assert len(kb.pages(doc_id)) == 2
    kb.process(doc_id)
    assert kb.get(doc_id)["status"] == "indexed"


@needs_poppler
def test_failed_pages_leave_document_partially_indexed(tmp_path, monkeypatch):
    kb = KnowledgeBase(tmp_path / "kb")
    doc_id, _ = kb.import_pdf(write_pdf(tmp_path / "l.pdf", TEXT), META)
    real = extract.page_text

    def flaky(path, page, **kwargs):
        if page == 2:
            raise extract.ExtractionError("PDF corrompido ou ilegível")
        return real(path, page, **kwargs)

    monkeypatch.setattr(extract, "page_text", flaky)
    kb.process(doc_id)
    doc = kb.get(doc_id)
    assert doc["status"] == "partial"
    assert "1 página" in doc["error"]
    assert fts(kb, "fluxo") == [1]


@needs_poppler
def test_garbled_pages_without_ocr_are_not_indexed(tmp_path, monkeypatch):
    kb = KnowledgeBase(tmp_path / "kb")
    doc_id, _ = kb.import_pdf(write_pdf(tmp_path / "l.pdf", TEXT), META)
    real = extract.page_text
    monkeypatch.setattr(extract, "ocr_available", lambda lang="por": False)
    monkeypatch.setattr(
        extract,
        "page_text",
        lambda p, n, **k: (
            real(p, n, **k).replace("a", "\ue027") if n == 2 else real(p, n, **k)
        ),
    )
    kb.process(doc_id)
    assert kb.get(doc_id)["status"] == "partial"
    assert fts(kb, "roteadores") == []


@needs_poppler
def test_check_index_detects_consistency(indexed):
    kb, _ = indexed
    result = kb.check_index()
    assert result["ok"] is True and result["chunks"] >= 2
