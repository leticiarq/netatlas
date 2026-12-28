"""`netatlas knowledge` subcommands: local import and management of the base."""

from __future__ import annotations

import argparse
import os
import signal
import sys
from collections import Counter
from pathlib import Path
from threading import Event
from typing import Any

from netatlas.atlas.documents import DocumentMeta, KnowledgeBase, KnowledgeError


def default_directory() -> Path:
    """Private default outside the repository; NETATLAS_KNOWLEDGE_DIR overrides."""
    configured = os.environ.get("NETATLAS_KNOWLEDGE_DIR")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".local/state/netatlas/knowledge"


def add_parser(commands: argparse._SubParsersAction) -> None:
    parser = commands.add_parser(
        "knowledge", help="base de conhecimento privada do Atlas"
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=None,
        help="diretório privado (padrão: NETATLAS_KNOWLEDGE_DIR ou "
        "~/.local/state/netatlas/knowledge)",
    )
    actions = parser.add_subparsers(dest="knowledge_action", required=True)
    add = actions.add_parser("import", help="importar um PDF local autorizado")
    add.add_argument("file", type=Path, metavar="ARQUIVO")
    add.add_argument("--title", required=True)
    add.add_argument("--author", action="append", default=[], dest="authors")
    add.add_argument("--edition")
    add.add_argument("--language", default="pt-BR")
    add.add_argument("--category", default="livro")
    add.add_argument("--priority", type=int, default=50)
    add.add_argument(
        "--process", action="store_true", help="processar logo após importar"
    )
    actions.add_parser("list", help="listar documentos")
    for name, text in (
        ("status", "estado, páginas e erros de um documento"),
        ("process", "extrair/retomar o processamento (uma página por vez)"),
        ("enable", "ativar a fonte"),
        ("disable", "desativar a fonte"),
        ("remove", "remover cópia privada e conteúdo derivado"),
    ):
        action = actions.add_parser(name, help=text)
        action.add_argument("id", metavar="ID")
        if name == "remove":
            action.add_argument(
                "--yes", action="store_true", help="confirmar sem perguntar"
            )


def _summary(kb: KnowledgeBase, doc_id: str) -> dict[str, Any]:
    pages = kb.pages(doc_id)
    return {
        "document": kb.get(doc_id),
        "pages": {
            "processed": len(pages),
            "by_method": dict(Counter(p["method"] for p in pages)),
            "by_status": dict(Counter(p["status"] for p in pages)),
            "printed_page": dict(
                Counter(p["printed_source"] or "unknown" for p in pages)
            ),
            "with_noise_lines": sum(1 for p in pages if p["noise_lines"]),
        },
        "errors": kb.page_errors(doc_id),
    }


def _process(kb: KnowledgeBase, doc_id: str) -> dict[str, Any]:
    """Run at low priority; the first Ctrl-C pauses after the current page."""
    os.nice(10)
    cancel = Event()

    def stop(signum: int, frame: Any) -> None:
        cancel.set()
        signal.signal(signal.SIGINT, signal.default_int_handler)
        print("\ninterrompendo após a página atual…", file=sys.stderr)

    previous = signal.signal(signal.SIGINT, stop)

    def progress(done: int, total: int) -> None:
        print(f"\rpáginas {done}/{total}", end="", file=sys.stderr, flush=True)

    try:
        kb.process(doc_id, cancel=cancel, progress=progress)
    finally:
        signal.signal(signal.SIGINT, previous)
        print(file=sys.stderr)
    return _summary(kb, doc_id)


def run(args: argparse.Namespace) -> object:
    """Execute a knowledge subcommand, returning a JSON-serializable result."""
    kb = KnowledgeBase(args.dir or default_directory())
    action = args.knowledge_action
    if action != "list" and action != "import":
        recovered = kb.recover_interrupted()
        if recovered:
            print("retomando processamento interrompido", file=sys.stderr)
    if action == "import":
        meta = DocumentMeta(
            title=args.title,
            authors=tuple(args.authors),
            edition=args.edition,
            language=args.language,
            category=args.category,
            priority=args.priority,
        )
        doc_id, created = kb.import_pdf(args.file, meta)
        if args.process:
            kb.recover_interrupted()
            return {"created": created, **_process(kb, doc_id)}
        return {"created": created, "document": kb.get(doc_id)}
    if action == "list":
        return kb.list_documents()
    if action == "status":
        return _summary(kb, args.id)
    if action == "process":
        return _process(kb, args.id)
    if action in {"enable", "disable"}:
        kb.set_enabled(args.id, action == "enable")
        return kb.get(args.id)
    title = kb.get(args.id)["title"]
    if not args.yes:
        if not sys.stdin.isatty():
            raise KnowledgeError("confirme a remoção com --yes")
        answer = input(
            f"Remover a cópia privada e o índice de '{title}'? "
            "O arquivo original não é alterado. [s/N] "
        )
        if answer.strip().lower() not in {"s", "sim"}:
            raise KnowledgeError("remoção cancelada")
    kb.remove(args.id)
    return kb.get(args.id)
