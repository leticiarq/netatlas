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
    structure = run(capsys, "knowledge", "--dir", base, "structure", doc["id"])
    assert structure["summary"]["sections_in_body"] == 0
    assert structure["gaps"] == []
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


def test_sync_and_search_without_any_model(tmp_path, capsys):
    base = str(tmp_path / "kb")
    synced = run(capsys, "knowledge", "--dir", base, "sync")
    assert synced["added"] > 100
    results = run(capsys, "knowledge", "--dir", base, "search", "Como funciona o ARP?")
    assert results and results[0]["location"]["route"].startswith("#")
    assert len(results[0]["excerpt"]) <= 300
    again = run(capsys, "knowledge", "--dir", base, "sync")
    assert again["added"] == 0 and again["unchanged"] == synced["added"]
    assert run(capsys, "knowledge", "--dir", base, "check")["ok"] is True


def test_search_rejects_empty_questions(tmp_path, capsys):
    with pytest.raises(SystemExit):
        cli.main(["knowledge", "--dir", str(tmp_path / "kb"), "search", "o que é?"])
    assert "termos" in capsys.readouterr().err


def test_knowledge_path_defaults(tmp_path):
    from netatlas.api_settings import DEFAULT_STATE_DIR, Settings

    token = "t" * 32
    default = Settings(token=token)
    assert default.knowledge_path == DEFAULT_STATE_DIR.parent / "knowledge"
    custom = Settings(token=token, state_dir=tmp_path / "state")
    assert custom.knowledge_path == tmp_path / "state" / "knowledge"
    explicit = Settings(token=token, knowledge_dir=tmp_path / "kb")
    assert explicit.knowledge_path == tmp_path / "kb"


@pytest.mark.parametrize(
    "extra, message",
    [
        (["--ollama-url", "http://192.168.1.20:11434"], "somente local"),
        (["--model", "gpt-oss:120b-cloud"], "remoto"),
    ],
)
def test_ask_refuses_remote_models_before_any_request(tmp_path, capsys, extra, message):
    with pytest.raises(SystemExit):
        cli.main(
            ["knowledge", "--dir", str(tmp_path / "kb"), "ask", "O que é ARP?", *extra]
        )
    assert message in capsys.readouterr().err


def test_ask_uses_the_local_model_and_returns_verified_references(
    tmp_path, capsys, monkeypatch
):
    from test_atlas_chat_api import FakeClient
    from test_atlas_rag import ECHO

    from netatlas.atlas import cli as atlas_cli

    fake = FakeClient(answer=ECHO)
    monkeypatch.setattr(atlas_cli, "_client", lambda args: fake)
    base = str(tmp_path / "kb")
    run(capsys, "knowledge", "--dir", base, "sync")
    result = run(
        capsys, "knowledge", "--dir", base, "ask", "Como funciona o ARP?",
        "--then", "Dê um exemplo cotidiano.",
    )  # fmt: skip
    assert [r["message"] for r in result] == [
        "Como funciona o ARP?",
        "Dê um exemplo cotidiano.",
    ]
    assert result[0]["references"][0]["id"] == "fonte-01"
    assert result[1]["conversation_id"] == result[0]["conversation_id"]
    assert fake.unloaded == 1


def test_ask_refuses_when_memory_is_short(tmp_path, capsys, monkeypatch):
    from test_atlas_chat_api import FakeClient

    from netatlas.atlas import cli as atlas_cli
    from netatlas.atlas import service

    monkeypatch.setattr(atlas_cli, "OllamaClient", lambda **kwargs: FakeClient())
    monkeypatch.setattr(service, "available_memory_mb", lambda: 1000)
    with pytest.raises(SystemExit):
        cli.main(["knowledge", "--dir", str(tmp_path / "kb"), "ask", "O que é ARP?"])
    assert "memória disponível insuficiente" in capsys.readouterr().err
