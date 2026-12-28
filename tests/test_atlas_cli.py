import json
import shutil

import pytest
from atlas_pdf import write_pdf

from netatlas import cli

needs_poppler = pytest.mark.skipif(
    not (shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="Poppler (pdftotext/pdfinfo) não instalado",
)
LINE = "A camada de rede encaminha datagramas entre roteadores usando tabelas. "


def run(capsys, *argv: str) -> object:
    assert cli.main(list(argv)) == 0
    return json.loads(capsys.readouterr().out)


@needs_poppler
def test_import_process_status_and_remove_through_cli(tmp_path, capsys, monkeypatch):
    niceness = []
    monkeypatch.setattr(cli.knowledge_cli.os, "nice", niceness.append)
    pdf = write_pdf(tmp_path / "livro.pdf", [[LINE, LINE], [LINE, LINE]])
    base = str(tmp_path / "kb")
    imported = run(
        capsys,
        "knowledge", "--dir", base, "import", str(pdf),
        "--title", "Livro", "--author", "A. Autora", "--author", "B. Autor",
        "--edition", "6ª", "--priority", "90", "--process",
    )  # fmt: skip
    doc = imported["document"]
    assert imported["created"] is True
    assert niceness == [10]
    assert doc["authors"] == ["A. Autora", "B. Autor"]
    assert imported["pages"]["processed"] == 2
    assert imported["pages"]["by_method"] == {"text": 2}
    listed = run(capsys, "knowledge", "--dir", base, "list")
    assert [d["id"] for d in listed] == [doc["id"]]
    status = run(capsys, "knowledge", "--dir", base, "status", doc["id"])
    assert status["errors"] == []
    disabled = run(capsys, "knowledge", "--dir", base, "disable", doc["id"])
    assert disabled["enabled"] is False
    removed = run(capsys, "knowledge", "--dir", base, "remove", doc["id"], "--yes")
    assert removed["status"] == "removed"
    assert pdf.exists()


def test_unknown_document_fails_cleanly_before_any_removal(tmp_path, capsys):
    base = str(tmp_path / "kb")
    with pytest.raises(SystemExit) as exc:
        cli.main(["knowledge", "--dir", base, "remove", "0" * 32])
    assert exc.value.code == 1
    assert "não encontrado" in capsys.readouterr().err


def test_knowledge_errors_are_reported_without_traceback(tmp_path, capsys):
    fake = tmp_path / "x.pdf"
    fake.write_text("não sou pdf")
    with pytest.raises(SystemExit) as exc:
        cli.main(
            [
                "knowledge",
                "--dir",
                str(tmp_path / "kb"),
                "import",
                str(fake),
                "--title",
                "X",
            ]
        )
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "não é um PDF" in err and "Traceback" not in err


def test_api_settings_accept_the_knowledge_directory_variable(monkeypatch, tmp_path):
    from netatlas.api_settings import Settings

    monkeypatch.setenv("NETATLAS_TOKEN", "t" * 32)
    monkeypatch.setenv("NETATLAS_KNOWLEDGE_DIR", str(tmp_path / "kb"))
    assert Settings.from_env().knowledge_dir == tmp_path / "kb"
