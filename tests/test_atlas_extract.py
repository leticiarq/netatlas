import shutil
import subprocess
from pathlib import Path

import pytest
from atlas_pdf import write_pdf

from netatlas.atlas import extract
from netatlas.atlas.extract import ExtractionError, assess, printed_page_candidate

needs_poppler = pytest.mark.skipif(
    not (shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="Poppler (pdftotext/pdfinfo) não instalado",
)


def test_assess_classifies_clean_text_as_ok():
    quality = assess("O controle de congestionamento do TCP ajusta a janela. " * 5)
    assert quality.status == "ok"
    assert quality.private_ratio == 0


def test_assess_flags_unmapped_private_use_glyphs_as_garbled():
    # Real failure seen in a printed-to-PDF book: glyphs without a Unicode map.
    text = "pa\ue027o\ue027e de des\ue027\ue01ano do cabeça\ue01eho " * 10
    quality = assess(text)
    assert quality.status == "garbled"
    assert quality.private_ratio > 0.1


def test_assess_flags_replacement_characters_as_garbled():
    assert assess("rede \ufffd\ufffd\ufffd camada " * 10).status == "garbled"


def test_assess_distinguishes_empty_and_sparse_pages():
    assert assess("  \n\f ").status == "empty"
    assert assess("Figura 4.1").status == "sparse"


def test_assess_keeps_math_and_technical_symbols_valid():
    text = "Taxa R = L/d; atraso ≈ 2·RTT; α ≤ 0,125 e β = 0,25 → TimeoutInterval. " * 4
    assert assess(text).status == "ok"


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (["226 • REDES DE COMPUTADORES E A INTERNET", "texto"], 226),
        (["CAMADA DE APLICAÇÃO •", "77", "texto"], 77),
        (["CAMADA DE TRANSPORTE • 205", "texto"], 205),
        (["texto sem cabeçalho numerado", "mais texto"], None),
        (["3.5 Transporte orientado para conexão", "texto"], None),
        (["22 6 • RED\ue003S D\ue003 COMPUTADORES", "texto"], 226),
        (["CAMADA DE TRANSPORTE + 1 59", "texto"], 159),
        (["A CAMADA DE REDE -» 240", "texto"], 240),
        (["CAMADA DE APLICAÇÃO - 9/", "texto"], None),
        (["P5.", "P6.", "P7."], None),
    ],
)
def test_printed_page_candidate_reads_only_running_headers(lines, expected):
    assert printed_page_candidate("\n".join(lines)) == expected


def test_header_check_rejects_files_that_are_not_pdf(tmp_path: Path):
    fake = tmp_path / "livro.pdf"
    fake.write_bytes(b"MZ\x90\x00 executable pretending to be a PDF")
    with pytest.raises(ExtractionError, match="não é um PDF"):
        extract.check_pdf_header(fake)


def test_header_check_rejects_empty_files(tmp_path: Path):
    empty = tmp_path / "vazio.pdf"
    empty.write_bytes(b"")
    with pytest.raises(ExtractionError):
        extract.check_pdf_header(empty)


@needs_poppler
def test_pdf_info_and_page_text_preserve_physical_pages(tmp_path: Path):
    pdf = write_pdf(
        tmp_path / "sintetico.pdf",
        [
            ["Capitulo de teste", "O protocolo ARP associa IP a MAC."],
            ["Segunda pagina", "Controle de fluxo usa a janela de recepcao."],
        ],
    )
    info = extract.pdf_info(pdf)
    assert info.pages == 2
    assert info.encrypted is False
    assert "ARP" in extract.page_text(pdf, 1)
    second = extract.page_text(pdf, 2)
    assert "janela de recepcao" in second and "ARP" not in second


@needs_poppler
def test_page_text_rejects_pages_outside_document(tmp_path: Path):
    pdf = write_pdf(tmp_path / "um.pdf", [["unica pagina"]])
    with pytest.raises(ExtractionError, match="página"):
        extract.page_text(pdf, 2)


@needs_poppler
def test_corrupted_pdf_is_reported_without_crashing(tmp_path: Path):
    broken = tmp_path / "quebrado.pdf"
    broken.write_bytes(b"%PDF-1.4\n1 0 obj << /Type /Catalog >> garbage")
    with pytest.raises(ExtractionError):
        extract.pdf_info(broken)


def test_tool_timeout_becomes_extraction_error(monkeypatch, tmp_path: Path):
    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="pdftotext", timeout=1)

    monkeypatch.setattr(extract, "_tool", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(subprocess, "run", slow)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    with pytest.raises(ExtractionError, match="tempo"):
        extract.page_text(pdf, 1, timeout=1)


def test_missing_tool_is_reported_clearly(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(shutil, "which", lambda *a, **k: None)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    with pytest.raises(ExtractionError, match="pdftotext"):
        extract.page_text(pdf, 1)


def test_ocr_uses_fixed_arguments_single_thread_and_cleans_temporaries(
    monkeypatch, tmp_path: Path
):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((argv, kwargs))
        if Path(argv[0]).name == "pdftoppm":
            Path(argv[-1] + ".png").write_bytes(b"png")
        else:
            Path(argv[2] + ".txt").write_text("Texto reconhecido\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, b"", b"")

    monkeypatch.setattr(extract, "_tool", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(subprocess, "run", fake_run)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    work = tmp_path / "work"
    work.mkdir()
    assert extract.ocr_page(pdf, 7, workdir=work) == "Texto reconhecido\n"
    render, ocr = calls
    assert render[0][:5] == ["/usr/bin/pdftoppm", "-f", "7", "-l", "7"]
    assert ocr[0][0] == "/usr/bin/tesseract" and "por" in ocr[0]
    assert all(kwargs.get("shell") is not True for _, kwargs in calls)
    assert ocr[1]["env"]["OMP_THREAD_LIMIT"] == "1"
    assert list(work.iterdir()) == []
