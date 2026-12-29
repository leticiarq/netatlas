import os
import shutil
import stat
from pathlib import Path
from threading import Event

import pytest
from atlas_pdf import write_pdf

from netatlas.atlas import documents, extract
from netatlas.atlas.documents import (
    DocumentMeta,
    KnowledgeBase,
    KnowledgeError,
    resolve_printed_pages,
)

needs_poppler = pytest.mark.skipif(
    not (shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="Poppler (pdftotext/pdfinfo) não instalado",
)

META = DocumentMeta(
    title="Livro sintético de redes",
    authors=("Autora Teste",),
    edition="1ª",
    language="pt-BR",
    category="livro",
    priority=90,
)

BODY = "O protocolo TCP oferece entrega confiável e controle de congestionamento. " * 3


def book(tmp_path: Path, pages: int = 3) -> Path:
    content = [
        [f"CAPITULO {i} {BODY[:60]}", BODY[60:120], BODY[120:]] for i in range(pages)
    ]
    return write_pdf(tmp_path / "origem.pdf", content)


@pytest.fixture
def kb(tmp_path: Path) -> KnowledgeBase:
    return KnowledgeBase(tmp_path / "knowledge")


def test_knowledge_directory_and_database_are_private(kb: KnowledgeBase):
    assert stat.S_IMODE(kb.directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(kb.database.stat().st_mode) == 0o600
    assert stat.S_IMODE((kb.directory / "documents").stat().st_mode) == 0o700


def test_rejects_group_or_world_readable_directory(tmp_path: Path):
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    shared.chmod(0o755)
    with pytest.raises(KnowledgeError, match="0700"):
        KnowledgeBase(shared)


@needs_poppler
def test_import_copies_privately_and_preserves_original(kb, tmp_path: Path):
    source = book(tmp_path)
    before = source.read_bytes()
    doc_id, created = kb.import_pdf(source, META)
    assert created
    assert source.read_bytes() == before
    stored = kb.directory / "documents" / f"{doc_id}.pdf"
    assert stored.read_bytes() == before
    assert stat.S_IMODE(stored.stat().st_mode) == 0o600
    doc = kb.get(doc_id)
    assert doc["status"] == "pending"
    assert doc["page_count"] == 3
    assert doc["size_bytes"] == len(before)
    assert doc["authors"] == ["Autora Teste"]
    # Public views never carry filesystem paths or the original file name.
    assert "origem" not in str(doc) and str(kb.directory) not in str(doc)


@needs_poppler
def test_identical_file_is_detected_by_hash_and_not_reprocessed(kb, tmp_path):
    source = book(tmp_path)
    first, _ = kb.import_pdf(source, META)
    copy = tmp_path / "copia com outro nome.pdf"
    copy.write_bytes(source.read_bytes())
    second, created = kb.import_pdf(copy, META)
    assert (second, created) == (first, False)
    assert len(list((kb.directory / "documents").iterdir())) == 1


def test_rejects_non_pdf_content_with_pdf_extension(kb, tmp_path):
    fake = tmp_path / "malware.pdf"
    fake.write_bytes(b"#!/bin/sh\necho owned\n")
    with pytest.raises(KnowledgeError, match="não é um PDF"):
        kb.import_pdf(fake, META)
    assert list((kb.directory / "documents").iterdir()) == []


def test_rejects_wrong_extension(kb, tmp_path):
    other = tmp_path / "livro.txt"
    other.write_bytes(b"%PDF-1.4\n")
    with pytest.raises(KnowledgeError, match="extensão"):
        kb.import_pdf(other, META)


def test_rejects_files_over_the_configured_limit(tmp_path):
    small = KnowledgeBase(tmp_path / "k", max_bytes=1024)
    big = tmp_path / "grande.pdf"
    big.write_bytes(b"%PDF-1.4\n" + b"0" * 4096)
    with pytest.raises(KnowledgeError, match="limite"):
        small.import_pdf(big, META)
    assert list((small.directory / "documents").iterdir()) == []


def test_rejects_special_files(kb, tmp_path):
    fifo = tmp_path / "fila.pdf"
    os.mkfifo(fifo)
    with pytest.raises(KnowledgeError, match="arquivo regular"):
        kb.import_pdf(fifo, META)


def test_default_limit_accepts_a_220_mib_book():
    assert documents.DEFAULT_MAX_BYTES >= 220_542_245


@pytest.mark.parametrize(
    "bad",
    [
        DocumentMeta("", (), None, "pt-BR", "livro", 50),
        DocumentMeta("x" * 301, (), None, "pt-BR", "livro", 50),
        DocumentMeta("Título", (), None, "pt-BR", "livro", 101),
        DocumentMeta("Título", ("a" * 201,), None, "pt-BR", "livro", 50),
        DocumentMeta("Título", (), None, "pt\nBR", "livro", 50),
    ],
)
def test_metadata_is_validated(bad):
    with pytest.raises(KnowledgeError):
        bad.validate()


@needs_poppler
def test_processing_checkpoints_each_page_and_uses_text_layer_when_clean(kb, tmp_path):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    seen = []
    kb.process(doc_id, progress=lambda done, total: seen.append((done, total)))
    assert seen[-1] == (3, 3)
    doc = kb.get(doc_id)
    assert doc["pages_done"] == 3
    pages = kb.pages(doc_id)
    assert [p["page"] for p in pages] == [1, 2, 3]
    assert {p["method"] for p in pages} == {"text"}
    assert "congestionamento" in kb.page_text(doc_id, 2)


@needs_poppler
def test_garbled_pages_go_to_ocr_and_failures_are_recorded(kb, tmp_path, monkeypatch):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    real = extract.page_text

    def garbled(path, page, **kwargs):
        text = real(path, page, **kwargs)
        return text.replace("o", "\ue027") if page == 2 else text

    def fake_ocr(path, page, *, workdir, **kwargs):
        assert stat.S_IMODE(workdir.stat().st_mode) == 0o700
        return "Texto do OCR: janela de congestionamento e retransmissão. " * 3

    monkeypatch.setattr(extract, "page_text", garbled)
    monkeypatch.setattr(extract, "ocr_available", lambda lang="por": True)
    monkeypatch.setattr(extract, "ocr_page", fake_ocr)
    kb.process(doc_id)
    methods = {p["page"]: p["method"] for p in kb.pages(doc_id)}
    assert methods == {1: "text", 2: "ocr", 3: "text"}
    assert "retransmissão" in kb.page_text(doc_id, 2)


@needs_poppler
def test_page_failure_does_not_abort_the_document(kb, tmp_path, monkeypatch):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    real = extract.page_text

    def flaky(path, page, **kwargs):
        if page == 3:
            raise extract.ExtractionError("falha ao extrair texto da página")
        return real(path, page, **kwargs)

    monkeypatch.setattr(extract, "page_text", flaky)
    kb.process(doc_id)
    doc = kb.get(doc_id)
    assert doc["pages_done"] == 3
    errors = kb.page_errors(doc_id)
    assert errors == [{"page": 3, "error": "falha ao extrair texto da página"}]


@needs_poppler
def test_cancel_stops_between_pages_and_resume_skips_finished_pages(
    kb, tmp_path, monkeypatch
):
    doc_id, _ = kb.import_pdf(book(tmp_path, pages=4), META)
    cancel = Event()
    calls = []
    real = extract.page_text

    def counting(path, page, **kwargs):
        calls.append(page)
        if page == 2:
            cancel.set()
        return real(path, page, **kwargs)

    monkeypatch.setattr(extract, "page_text", counting)
    kb.process(doc_id, cancel=cancel)
    doc = kb.get(doc_id)
    assert doc["pages_done"] == 2 and doc["status"] == "pending"
    assert "interromp" in doc["error"]
    calls.clear()
    kb.process(doc_id)
    assert calls == [3, 4]
    assert kb.get(doc_id)["pages_done"] == 4


@needs_poppler
def test_interrupted_processing_is_recovered_as_pending(kb, tmp_path):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    with kb._connect() as db:
        db.execute("UPDATE documents SET status='processing' WHERE id=?", (doc_id,))
    assert kb.recover_interrupted() == [doc_id]
    assert kb.get(doc_id)["status"] == "pending"


@needs_poppler
def test_only_one_worker_processes_a_knowledge_base(kb, tmp_path):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    with kb.worker_lock():
        with pytest.raises(KnowledgeError, match="em andamento"):
            kb.process(doc_id)


@needs_poppler
def test_remove_deletes_private_copy_pages_and_content_but_not_original(kb, tmp_path):
    source = book(tmp_path)
    doc_id, _ = kb.import_pdf(source, META)
    kb.process(doc_id)
    kb.remove(doc_id)
    assert source.exists()
    assert list((kb.directory / "documents").iterdir()) == []
    assert kb.pages(doc_id) == []
    assert kb.get(doc_id)["status"] == "removed"
    # Re-importing the same file revives the record and processes it again.
    again, created = kb.import_pdf(source, META)
    assert again == doc_id and created
    assert kb.get(doc_id)["status"] == "pending"


@needs_poppler
def test_enable_and_disable(kb, tmp_path):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    kb.set_enabled(doc_id, False)
    assert kb.get(doc_id)["enabled"] is False
    kb.set_enabled(doc_id, True)
    assert kb.get(doc_id)["enabled"] is True


def test_unknown_or_malformed_ids_are_rejected(kb):
    with pytest.raises(KnowledgeError, match="não encontrado"):
        kb.get("0" * 32)
    with pytest.raises(KnowledgeError, match="identificador"):
        kb.get("../../etc/passwd")


def test_printed_pages_verified_by_neighbours_and_inferred_between_anchors():
    candidates = {
        24: [],
        25: [1],
        26: [2],
        27: [],
        28: [],
        29: [5, 9],  # one good reading, one noisy one
        30: [7],  # isolated misreading: 30 - 7 = 23 disagrees with neighbours
        31: [7],
        32: [8],
        60: [],
        90: [66],
    }
    result = resolve_printed_pages(candidates)
    assert result[25] == (1, "verified")
    assert result[26] == (2, "verified")
    assert result[27] == (3, "inferred")
    assert result[29] == (5, "verified")
    assert result[30] == (6, "inferred")
    assert result[31] == (7, "verified")
    # Front matter before the first anchor and long unanchored gaps stay unknown.
    assert 24 not in result
    assert 60 not in result
    assert 90 not in result


def test_printed_pages_never_inferred_across_offset_changes():
    candidates = {1: [1], 2: [2], 3: [], 4: [10], 5: [11]}
    result = resolve_printed_pages(candidates)
    assert result[1] == (1, "verified") and result[5] == (11, "verified")
    assert 3 not in result


def test_consistent_ocr_misreads_are_not_verified():
    # Pages 44-48 print 20-24, but OCR reads "6" as "5" in the same way on
    # each of them, so they corroborate one another with a wrong offset.
    candidates = {page: [page - 24] for page in range(30, 61)}
    for page in range(44, 49):
        candidates[page] = [page - 34]
    result = resolve_printed_pages(candidates)
    for page in range(44, 49):
        assert result.get(page) == (page - 24, "inferred")
    assert result[43] == (19, "verified") and result[49] == (25, "verified")


def test_lone_reading_agreeing_with_anchors_on_both_sides_bridges_a_gap():
    candidates = {page: [page - 24] for page in range(170, 192)}
    candidates |= {201: [177], 209: [185], 214: [190], 215: [191]}
    result = resolve_printed_pages(candidates)
    assert result[201] == (177, "verified") and result[209] == (185, "verified")
    assert result[195] == (171, "inferred") and result[212] == (188, "inferred")
    # Without agreement on both sides a lone reading stays unverified.
    alone = resolve_printed_pages({100: [76], 101: [77], 130: [90]})
    assert 130 not in alone


def test_isolated_readings_that_break_page_order_are_ignored():
    candidates = {page: [page - 24] for page in range(30, 61)}
    candidates[40] = [3]  # a figure label read as page number
    candidates[41] = [3, 17]  # header and a stray digit on one page
    result = resolve_printed_pages(candidates)
    assert result[40] == (16, "inferred")
    assert result[41] == (17, "verified")


@needs_poppler
def test_resume_retries_failed_pages_without_redoing_good_ones(
    kb, tmp_path, monkeypatch
):
    doc_id, _ = kb.import_pdf(book(tmp_path), META)
    real = extract.page_text
    calls = []
    failures = []

    def flaky_once(path, page, **kwargs):
        calls.append(page)
        if page == 2 and not failures:
            failures.append(page)
            raise extract.ExtractionError("tempo de extração esgotado")
        return real(path, page, **kwargs)

    monkeypatch.setattr(extract, "page_text", flaky_once)
    kb.process(doc_id)
    assert kb.page_errors(doc_id) == [
        {"page": 2, "error": "tempo de extração esgotado"}
    ]
    calls.clear()
    kb.process(doc_id)
    assert calls == [2]
    assert kb.page_errors(doc_id) == []
    assert kb.get(doc_id)["pages_done"] == 3


def test_external_tools_run_in_their_own_session(monkeypatch, tmp_path):
    seen = {}

    def fake_run(argv, **kwargs):
        seen.update(kwargs)
        raise OSError

    monkeypatch.setattr(extract, "_tool", lambda name: name)
    monkeypatch.setattr(extract.subprocess, "run", fake_run)
    with pytest.raises(extract.ExtractionError):
        extract.page_text(tmp_path / "x.pdf", 1)
    assert seen["start_new_session"] is True
    assert "HOME" not in seen["env"] and "NETATLAS_TOKEN" not in seen["env"]


def test_new_parent_directories_are_created_private(tmp_path):
    KnowledgeBase(tmp_path / "state" / "knowledge")
    assert stat.S_IMODE((tmp_path / "state").stat().st_mode) == 0o700
