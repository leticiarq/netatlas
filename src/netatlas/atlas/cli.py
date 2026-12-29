"""`netatlas knowledge` subcommands: local import and management of the base."""

from __future__ import annotations

import argparse
import os
import resource
import signal
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from typing import Any

from netatlas.atlas import catalog, rag, semantic
from netatlas.atlas.documents import DocumentMeta, KnowledgeBase, KnowledgeError
from netatlas.atlas.llm import (
    DEFAULT_MODEL,
    DEFAULT_URL,
    ModelUnavailable,
    OllamaClient,
)
from netatlas.atlas.retrieval import QueryError, SearchFilters, search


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
    actions.add_parser(
        "sync", help="indexar artigos, protocolos, ajuda e glossário do NetAtlas"
    )
    actions.add_parser("check", help="verificar a integridade do índice")
    actions.add_parser(
        "embed",
        help="gerar os vetores da busca semântica (opcional; só trechos novos)",
    )
    find = actions.add_parser("search", help="pesquisa textual na base")
    find.add_argument("question", metavar="PERGUNTA")
    find.add_argument("--limit", type=int, default=6)
    find.add_argument("--chapter", type=int)
    find.add_argument("--category")
    find.add_argument("--document", action="append", dest="documents")
    answer = actions.add_parser(
        "answer", help="Atlas Conhecimento: resposta estruturada, sem IA generativa"
    )
    answer.add_argument("question", metavar="PERGUNTA")
    ask = actions.add_parser(
        "ask", help="legado e experimental: resposta gerada por um Ollama local"
    )
    ask.add_argument("question", metavar="PERGUNTA")
    ask.add_argument(
        "--then",
        action="append",
        default=[],
        metavar="MENSAGEM",
        help="pergunta de acompanhamento na mesma conversa (repetível)",
    )
    ask.add_argument("--model", default=DEFAULT_MODEL)
    ask.add_argument("--ollama-url", default=DEFAULT_URL)
    for name, text in (
        ("status", "estado, páginas e erros de um documento"),
        ("process", "extrair/retomar o processamento (uma página por vez)"),
        ("reindex", "recriar trechos a partir das páginas já extraídas"),
        ("evaluate", "avaliar a recuperação com perguntas de referência"),
        ("structure", "seções do corpo do livro comparadas ao sumário"),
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
        if name == "evaluate":
            action.add_argument(
                "--rewrite",
                action="store_true",
                help="comparar com a reformulação pelo modelo local (requer Ollama)",
            )
            action.add_argument(
                "--modes",
                action="store_true",
                help="comparar as buscas textual, semântica e híbrida",
            )
            action.add_argument("--model", default=DEFAULT_MODEL)
            action.add_argument("--ollama-url", default=DEFAULT_URL)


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


def location(hit: Any) -> dict[str, Any]:
    """Where a result is, using only verified metadata."""
    place: dict[str, Any] = {
        "document": hit.document_title,
        "edition": hit.edition,
        "chapter": hit.chapter,
        "chapter_title": hit.chapter_title,
        "section": hit.subsection or hit.section,
        "section_title": hit.subsection_title or hit.section_title,
        "pdf_pages": [hit.page_start, hit.page_end] if hit.page_start else None,
        "printed_pages": (
            [hit.printed_start, hit.printed_end] if hit.printed_start else None
        ),
        "printed_pages_source": hit.printed_source,
        "route": hit.route,
    }
    return {key: value for key, value in place.items() if value is not None}


def _search(kb: KnowledgeBase, args: argparse.Namespace) -> list[dict[str, Any]]:
    try:
        hits = search(
            kb,
            args.question,
            limit=args.limit,
            filters=SearchFilters(
                document_ids=args.documents,
                chapter=args.chapter,
                category=args.category,
            ),
        )
    except QueryError as exc:
        raise KnowledgeError(str(exc)) from None
    return [
        {
            "location": location(hit),
            "excerpt": "".join(s["text"] for s in hit.excerpt),
            "flags": hit.flags,
            "score": hit.score,
        }
        for hit in hits
    ]


def _answer(kb: KnowledgeBase, args: argparse.Namespace) -> dict[str, Any]:
    from netatlas.atlas.service import available_memory_mb, knowledge_answer

    finder = semantic.SemanticSearch(kb.directory, memory=available_memory_mb)
    try:
        found = knowledge_answer(kb, args.question, finder)
    except QueryError as exc:
        raise KnowledgeError(str(exc)) from None
    return {**found["answer"], "retrieval": found["retrieval"]}


def _client(args: argparse.Namespace) -> OllamaClient:
    try:
        client = OllamaClient(url=args.ollama_url, model=args.model)
    except ValueError as exc:
        raise KnowledgeError(str(exc)) from None
    status = client.status()
    if not status["available"]:
        raise KnowledgeError(status["reason"])
    from netatlas.atlas.service import AtlasUnavailable, ensure_memory

    try:
        ensure_memory(client)
    except AtlasUnavailable as exc:
        raise KnowledgeError(str(exc)) from None
    return client


def _ask(kb: KnowledgeBase, args: argparse.Namespace) -> list[dict[str, Any]]:
    """Answer in the terminal; tokens go to stderr, the result to stdout as JSON."""
    client = _client(args)
    conversation = rag.Conversations().get_or_create(None)
    results = []
    try:
        for message in [args.question, *args.then]:
            print(f"\n> {message}", file=sys.stderr)
            done: dict[str, Any] = {}
            sources: list[Any] = []
            for event in rag.answer_events(kb, client, conversation, message):
                if event["type"] == "token":
                    print(event["text"], end="", file=sys.stderr, flush=True)
                elif event["type"] == "retrieval":
                    sources = event["sources"]
                    reasons = event["insufficient"]
                elif event["type"] == "done":
                    done = event
            print(file=sys.stderr)
            results.append(
                {
                    "message": message,
                    "insufficient": reasons,
                    "references": [
                        s for s in sources if s["id"] in done.get("citations", [])
                    ],
                    "retrieved": sources,
                    **{k: v for k, v in done.items() if k != "type"},
                }
            )
    except (ModelUnavailable, TimeoutError) as exc:
        raise KnowledgeError(str(exc)) from None
    finally:
        client.unload()
    return results


@contextmanager
def _interruptible(unit: str) -> Iterator[tuple[Event, Callable[[int, int], None]]]:
    """Low priority; the first Ctrl-C stops at the next checkpoint."""
    os.nice(10)
    cancel = Event()

    def stop(signum: int, frame: Any) -> None:
        cancel.set()
        signal.signal(signal.SIGINT, signal.default_int_handler)
        print("\ninterrompendo no próximo ponto seguro…", file=sys.stderr)

    previous = signal.signal(signal.SIGINT, stop)

    def progress(done: int, total: int) -> None:
        print(f"\r{unit} {done}/{total}", end="", file=sys.stderr, flush=True)

    try:
        yield cancel, progress
    finally:
        signal.signal(signal.SIGINT, previous)
        print(file=sys.stderr)


def _process(kb: KnowledgeBase, doc_id: str) -> dict[str, Any]:
    with _interruptible("páginas") as (cancel, progress):
        kb.process(doc_id, cancel=cancel, progress=progress)
    return _summary(kb, doc_id)


def _embed(kb: KnowledgeBase) -> dict[str, Any]:
    """Vectors for new or changed chunks; reports the measured memory peak."""
    try:
        embedder = semantic.Embedder(kb.directory)
    except semantic.SemanticUnavailable as exc:
        raise KnowledgeError(str(exc)) from None
    with _interruptible("trechos") as (cancel, progress):
        result = semantic.index_embeddings(
            kb, embedder, cancel=cancel, progress=progress
        )
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # KiB on Linux
    return {**result, "peak_memory_mb": round(peak / 1024)}


def run(args: argparse.Namespace) -> object:
    """Execute a knowledge subcommand, returning a JSON-serializable result."""
    kb = KnowledgeBase(args.dir or default_directory())
    action = args.knowledge_action
    if action not in {
        "list",
        "import",
        "search",
        "check",
        "sync",
        "evaluate",
        "structure",
        "answer",
        "ask",
        "embed",
    }:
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
    if action == "sync":
        return kb.sync_text_sources(catalog.builtin_sources())
    if action == "answer":
        return _answer(kb, args)
    if action == "embed":
        return _embed(kb)
    if action == "check":
        return kb.check_index()
    if action == "search":
        return _search(kb, args)
    if action == "reindex":
        return kb.reindex(args.id)
    if action == "evaluate":
        from netatlas.atlas.evaluation import compare_modes, compare_rewrite, evaluate

        kb.get(args.id)
        if args.modes:
            try:
                finder = semantic.SemanticSearch(kb.directory)
                return compare_modes(kb, args.id, finder)
            except semantic.SemanticUnavailable as exc:
                raise KnowledgeError(str(exc)) from None
        if args.rewrite:
            return compare_rewrite(kb, args.id, _client(args))
        return evaluate(kb, args.id)
    if action == "ask":
        return _ask(kb, args)
    if action == "structure":
        from netatlas.atlas.evaluation import structure_report

        kb.get(args.id)
        return structure_report(kb, args.id)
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
