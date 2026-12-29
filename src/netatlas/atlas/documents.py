"""Private document management: import, page extraction with checkpoints, removal.

Imported files are untrusted. The original is never modified; a private copy
named by an internal id is processed one page at a time. Every page is
committed as it finishes, so an interrupted import resumes where it stopped.
"""

from __future__ import annotations

import bisect
import fcntl
import hashlib
import json
import os
import re
import stat
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from typing import Any

from netatlas.atlas import chunking, extract, store

DEFAULT_MAX_BYTES = 256 * 1024 * 1024
_ID = re.compile(r"^[0-9a-f]{32}$")
_TEXT_FIELD = re.compile(r"^[^\x00-\x1f\x7f]*$")
PUBLIC_FIELDS = (
    "id",
    "kind",
    "origin",
    "route",
    "title",
    "authors",
    "edition",
    "language",
    "category",
    "priority",
    "enabled",
    "status",
    "phase",
    "error",
    "size_bytes",
    "page_count",
    "pages_done",
    "chunk_count",
    "extract_seconds",
    "index_seconds",
    "imported_at",
    "updated_at",
    "indexed_at",
)


def text_source_id(key: str) -> str:
    """Stable document id of a text shipped with NetAtlas."""
    return hashlib.sha256(key.encode()).hexdigest()[:32]


@dataclass(frozen=True)
class TextSource:
    """A text document shipped with NetAtlas (article, protocol, help, glossary).

    `key` is its stable identity; `route` the internal page that cites it.
    `sections` gives per-entry routes for sources such as the glossary.
    """

    key: str
    title: str
    category: str
    priority: int
    route: str
    text: str
    language: str = "pt-BR"
    sections: tuple[tuple[str, str, str], ...] = ()


class KnowledgeError(Exception):
    """A knowledge-base operation failed; the message is safe to show."""


@dataclass(frozen=True)
class DocumentMeta:
    title: str
    authors: tuple[str, ...]
    edition: str | None
    language: str
    category: str
    priority: int

    def validate(self) -> None:
        texts = [self.title, self.language, self.category, *self.authors]
        if self.edition is not None:
            texts.append(self.edition)
        if not self.title.strip() or len(self.title) > 300:
            raise KnowledgeError("título obrigatório, até 300 caracteres")
        if len(self.authors) > 20 or any(len(a) > 200 for a in self.authors):
            raise KnowledgeError("até 20 autores com até 200 caracteres")
        if self.edition is not None and len(self.edition) > 50:
            raise KnowledgeError("edição com até 50 caracteres")
        if not 2 <= len(self.language) <= 20 or not 1 <= len(self.category) <= 50:
            raise KnowledgeError("idioma ou categoria inválidos")
        if type(self.priority) is not int or not 0 <= self.priority <= 100:
            raise KnowledgeError("prioridade deve estar entre 0 e 100")
        if any(not _TEXT_FIELD.match(t) for t in texts):
            raise KnowledgeError("metadados não podem conter caracteres de controle")


_INSERT_CHUNK = (
    "INSERT INTO chunks (document_id, ordinal, heading, text, tokens, page_start, "
    "page_end, printed_start, printed_end, printed_source, chapter, chapter_title, "
    "section, section_title, subsection, subsection_title, route, flags, "
    "unreadable_lines) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
    "?, ?)"
)


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def noise_lines(text: str) -> int:
    """Count OCR debris lines (figures, equations) in a page."""
    return sum(1 for line in text.splitlines() if extract.is_debris_line(line))


def resolve_printed_pages(
    candidates: dict[int, list[int]], *, window: int = 3, max_gap: int = 20
) -> dict[int, tuple[int, str]]:
    """Map physical pages to printed numbers using only corroborated evidence.

    A header reading is *verified* when another reading within `window` pages
    implies the same physical−printed offset. Pages between two verified
    anchors with the same offset, no more than `max_gap` apart, are *inferred*.
    Everything else stays unknown: no number is guessed.

    Readings are first reduced to the largest set whose printed numbers grow
    with the physical page. OCR can misread a header digit the same way on
    several consecutive pages (e.g. "16x" as "15x"); those readings agree with
    each other, but they break the page order and are discarded here.
    """
    ordered = _page_order(candidates)
    offsets: dict[int, set[int]] = {}
    for page, printed in ordered:
        offsets.setdefault(page, set()).add(page - printed)
    verified: dict[int, int] = {}
    for page, own in offsets.items():
        for offset in sorted(own):
            if any(
                offset in offsets.get(other, ())
                for other in range(page - window, page + window + 1)
                if other != page
            ):
                verified[page] = offset
                break
    # A lone reading is also verified when the nearest verified anchors on
    # both sides, each within `max_gap`, imply the same offset.
    anchors = sorted(verified)
    for page, own in offsets.items():
        if page in verified:
            continue
        index = bisect.bisect_left(anchors, page)
        if 0 < index < len(anchors):
            left, right = anchors[index - 1], anchors[index]
            same = verified[left] == verified[right]
            close = page - left <= max_gap and right - page <= max_gap
            if same and close and verified[left] in own:
                verified[page] = verified[left]
    result = {page: (page - off, "verified") for page, off in verified.items()}
    anchors = sorted(verified)
    for left, right in zip(anchors, anchors[1:], strict=False):
        if verified[left] != verified[right] or right - left > max_gap:
            continue
        for page in range(left + 1, right):
            result[page] = (page - verified[left], "inferred")
    return result


def _page_order(candidates: dict[int, list[int]]) -> list[tuple[int, int]]:
    """Longest chain of (page, printed) with printed strictly increasing.

    At most one reading per page is kept: within a page, candidates are
    visited in decreasing order, so two of them can never both extend a chain.
    """
    readings = sorted(
        (
            (page, c)
            for page, values in candidates.items()
            for c in set(values)
            if c >= 1
        ),
        key=lambda r: (r[0], -r[1]),
    )
    tails: list[int] = []  # index of the reading ending the best chain per length
    tail_values: list[int] = []  # printed number of those readings
    previous: list[int | None] = []
    for index, (_, printed) in enumerate(readings):
        length = bisect.bisect_left(tail_values, printed)
        previous.append(tails[length - 1] if length else None)
        if length == len(tails):
            tails.append(index)
            tail_values.append(printed)
        else:
            tails[length] = index
            tail_values[length] = printed
    chain: list[tuple[int, int]] = []
    cursor = tails[-1] if tails else None
    while cursor is not None:
        chain.append(readings[cursor])
        cursor = previous[cursor]
    return chain[::-1]


class KnowledgeBase:
    """All Atlas private data lives under one 0700 directory."""

    def __init__(
        self,
        directory: Path,
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        ocr_lang: str = "por",
    ) -> None:
        try:
            self.directory = store.private_directory(directory)
            self.documents_dir = store.private_directory(directory / "documents")
            self.work_dir = store.private_directory(directory / "work")
            self.database = directory / "knowledge.sqlite3"
            store.initialize(self.database)
        except (PermissionError, OSError, ValueError) as exc:
            raise KnowledgeError(
                f"base de conhecimento inacessível: {exc}"
                if isinstance(exc, PermissionError)
                else "base de conhecimento inacessível"
            ) from None
        self.max_bytes = max_bytes
        self.ocr_lang = ocr_lang

    # -- storage helpers -------------------------------------------------
    @contextmanager
    def _connect(self) -> Iterator[Any]:
        with store.connect(self.database) as db:
            yield db

    def _private_copy(self, doc_id: str) -> Path:
        return self.documents_dir / f"{doc_id}.pdf"

    @staticmethod
    def _check_id(doc_id: str) -> str:
        if not isinstance(doc_id, str) or not _ID.match(doc_id):
            raise KnowledgeError("identificador de documento inválido")
        return doc_id

    def _row(self, db: Any, doc_id: str) -> Any:
        row = db.execute(
            "SELECT * FROM documents WHERE id=?", (self._check_id(doc_id),)
        ).fetchone()
        if row is None:
            raise KnowledgeError("documento não encontrado")
        return row

    @staticmethod
    def _public(row: Any) -> dict[str, Any]:
        data = {key: row[key] for key in PUBLIC_FIELDS}
        data["authors"] = json.loads(row["authors"])
        data["enabled"] = bool(row["enabled"])
        return data

    # -- queries -----------------------------------------------------------
    def list_documents(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM documents ORDER BY priority DESC, imported_at"
            ).fetchall()
        return [self._public(row) for row in rows]

    def get(self, doc_id: str) -> dict[str, Any]:
        with self._connect() as db:
            return self._public(self._row(db, doc_id))

    def pages(self, doc_id: str) -> list[dict[str, Any]]:
        """Per-page extraction metadata, without the text itself."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT page, method, status, bad_ratio, noise_lines, printed_page, "
                "printed_source, error, seconds FROM pages WHERE document_id=? "
                "ORDER BY page",
                (self._check_id(doc_id),),
            ).fetchall()
        return [dict(row) for row in rows]

    def page_text(self, doc_id: str, page: int) -> str:
        with self._connect() as db:
            row = db.execute(
                "SELECT text FROM pages WHERE document_id=? AND page=?",
                (self._check_id(doc_id), page),
            ).fetchone()
        if row is None:
            raise KnowledgeError("página não processada")
        return row["text"]

    def page_errors(self, doc_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT page, error FROM pages WHERE document_id=? AND "
                "status='failed' ORDER BY page",
                (self._check_id(doc_id),),
            ).fetchall()
        return [dict(row) for row in rows]

    # -- import ------------------------------------------------------------
    def import_pdf(self, source: Path, meta: DocumentMeta) -> tuple[str, bool]:
        """Copy a local PDF into private storage; return (id, created).

        An identical file (same SHA-256) is not stored or processed twice.
        """
        meta.validate()
        if source.suffix.lower() != ".pdf":
            raise KnowledgeError("extensão inválida: apenas .pdf")
        try:
            info = source.stat()
        except OSError:
            raise KnowledgeError("arquivo de origem inacessível") from None
        if not stat.S_ISREG(info.st_mode):
            raise KnowledgeError("a origem deve ser um arquivo regular")
        if info.st_size > self.max_bytes:
            raise KnowledgeError("arquivo excede o limite de importação")
        temporary = self.documents_dir / f".import-{uuid.uuid4().hex}.part"
        try:
            digest = self._copy(source, temporary)
            try:
                extract.check_pdf_header(temporary)
                pdf = extract.pdf_info(temporary)
            except extract.ExtractionError as exc:
                raise KnowledgeError(str(exc)) from None
            if pdf.encrypted:
                raise KnowledgeError("PDF criptografado ou protegido por senha")
            return self._register(temporary, digest, meta, pdf.pages)
        finally:
            temporary.unlink(missing_ok=True)

    def _copy(self, source: Path, target: Path) -> str:
        digest = hashlib.sha256()
        size = 0
        try:
            out = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with open(source, "rb") as src, os.fdopen(out, "wb") as dst:
                while block := src.read(1024 * 1024):
                    size += len(block)
                    if size > self.max_bytes:
                        raise KnowledgeError("arquivo excede o limite de importação")
                    digest.update(block)
                    dst.write(block)
        except OSError:
            raise KnowledgeError("falha ao copiar o arquivo de origem") from None
        if size == 0:
            raise KnowledgeError("o arquivo não é um PDF")
        return digest.hexdigest()

    def _register(
        self, temporary: Path, digest: str, meta: DocumentMeta, pages: int
    ) -> tuple[str, bool]:
        now = _now()
        values = (
            meta.title.strip(),
            json.dumps(list(meta.authors), ensure_ascii=False),
            meta.edition,
            meta.language,
            meta.category,
            meta.priority,
        )
        with self._connect() as db:
            row = db.execute(
                "SELECT id, status FROM documents WHERE sha256=?", (digest,)
            ).fetchone()
            if row is not None and row["status"] != "removed":
                return row["id"], False
            doc_id = row["id"] if row is not None else uuid.uuid4().hex
            os.replace(temporary, self._private_copy(doc_id))
            if row is None:
                db.execute(
                    "INSERT INTO documents (id, sha256, kind, title, authors, "
                    "edition, language, category, priority, status, size_bytes, "
                    "page_count, imported_at, updated_at) VALUES "
                    "(?, ?, 'pdf', ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)",
                    (doc_id, digest, *values, self._size(doc_id), pages, now, now),
                )
            else:
                db.execute(
                    "UPDATE documents SET title=?, authors=?, edition=?, language=?, "
                    "category=?, priority=?, status='pending', phase=NULL, "
                    "error=NULL, pages_done=0, chunk_count=0, extract_seconds=0, "
                    "index_seconds=NULL, enabled=1, page_count=?, imported_at=?, "
                    "updated_at=?, indexed_at=NULL WHERE id=?",
                    (*values, pages, now, now, doc_id),
                )
        return doc_id, True

    def _size(self, doc_id: str) -> int:
        return self._private_copy(doc_id).stat().st_size

    # -- lifecycle ---------------------------------------------------------
    @contextmanager
    def worker_lock(self) -> Iterator[None]:
        """One processing worker per knowledge base, across CLI and API."""
        path = self.directory / "worker.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise KnowledgeError("processamento já em andamento") from None
            yield

    def recover_interrupted(self) -> list[str]:
        """Mark documents left 'processing' by a dead worker as pending."""
        try:
            with self.worker_lock():
                with self._connect() as db:
                    rows = db.execute(
                        "SELECT id FROM documents WHERE status='processing'"
                    ).fetchall()
                    db.execute(
                        "UPDATE documents SET status='pending', updated_at=?, "
                        "error='processamento interrompido; será retomado' "
                        "WHERE status='processing'",
                        (_now(),),
                    )
        except KnowledgeError:
            return []  # a live worker owns them
        return [row["id"] for row in rows]

    def set_enabled(self, doc_id: str, enabled: bool) -> None:
        with self._connect() as db:
            self._row(db, doc_id)
            db.execute(
                "UPDATE documents SET enabled=?, updated_at=? WHERE id=?",
                (int(enabled), _now(), doc_id),
            )

    def remove(self, doc_id: str) -> None:
        """Delete the private copy and all derived content; keep a tombstone."""
        with self.worker_lock():
            with self._connect() as db:
                self._row(db, doc_id)
                derived = db.execute(
                    "SELECT heading, text FROM chunks WHERE document_id=?", (doc_id,)
                ).fetchall()
                db.executemany(
                    "DELETE FROM embeddings WHERE digest=?",
                    [(store.chunk_digest(r["heading"], r["text"]),) for r in derived],
                )
                db.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
                db.execute("DELETE FROM pages WHERE document_id=?", (doc_id,))
                db.execute(
                    "UPDATE documents SET status='removed', enabled=0, phase=NULL, "
                    "error=NULL, pages_done=0, chunk_count=0, updated_at=? "
                    "WHERE id=?",
                    (_now(), doc_id),
                )
            self._private_copy(doc_id).unlink(missing_ok=True)

    # -- processing --------------------------------------------------------
    def process(
        self,
        doc_id: str,
        *,
        cancel: Event | None = None,
        progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Extract remaining pages one at a time, committing after each page."""
        with self.worker_lock():
            with self._connect() as db:
                row = self._row(db, doc_id)
                if row["status"] == "removed":
                    raise KnowledgeError("documento removido")
                db.execute(
                    "UPDATE documents SET status='processing', phase='extract', "
                    "error=NULL, updated_at=? WHERE id=?",
                    (_now(), doc_id),
                )
                done = {
                    r["page"]
                    for r in db.execute(
                        "SELECT page FROM pages WHERE document_id=? "
                        "AND status != 'failed'",
                        (doc_id,),
                    )
                }
            total = row["page_count"]
            path = self._private_copy(doc_id)
            if not path.is_file():
                return self._fail(doc_id, "cópia privada do documento ausente")
            ocr = extract.ocr_available(self.ocr_lang)
            for page in range(1, total + 1):
                if page in done:
                    continue
                if cancel is not None and cancel.is_set():
                    return self._pause(doc_id)
                self._extract_page(doc_id, path, page, ocr)
                done.add(page)
                if progress is not None:
                    progress(len(done), total)
            self._finish_extraction(doc_id)
            self._index(doc_id)
            return self.get(doc_id)

    def _extract_page(self, doc_id: str, path: Path, page: int, ocr: bool) -> None:
        started = time.monotonic()
        record: dict[str, Any] = {"layer_candidate": None, "ocr_candidate": None}
        try:
            layer = extract.page_text(path, page)
            record["layer_candidate"] = extract.printed_page_candidate(layer)
            quality = extract.assess(layer)
            text, method = layer, "text"
            if quality.status != "ok" and ocr:
                text = extract.ocr_page(
                    path, page, workdir=self.work_dir, lang=self.ocr_lang
                )
                record["ocr_candidate"] = extract.printed_page_candidate(text)
                quality, method = extract.assess(text), "ocr"
            if quality.status == "empty":
                method = "none" if method == "text" else method
            record.update(
                method=method,
                status=quality.status,
                bad_ratio=quality.private_ratio,
                noise=noise_lines(text),
                text=text,
                error=None,
            )
        except extract.ExtractionError as exc:
            record.update(
                method="none",
                status="failed",
                bad_ratio=0,
                noise=0,
                text="",
                error=str(exc),
            )
        with self._connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO pages (document_id, page, method, status, "
                "bad_ratio, noise_lines, layer_candidate, ocr_candidate, text, "
                "error, seconds) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    doc_id,
                    page,
                    record["method"],
                    record["status"],
                    record["bad_ratio"],
                    record["noise"],
                    record["layer_candidate"],
                    record["ocr_candidate"],
                    record["text"],
                    record["error"],
                    round(time.monotonic() - started, 3),
                ),
            )
            db.execute(
                "UPDATE documents SET pages_done=(SELECT COUNT(*) FROM pages "
                "WHERE document_id=?), extract_seconds=extract_seconds+?, "
                "updated_at=? WHERE id=?",
                (doc_id, time.monotonic() - started, _now(), doc_id),
            )

    def _finish_extraction(self, doc_id: str) -> None:
        self._resolve_printed(doc_id)
        with self._connect() as db:
            # Indexing is a separate phase; until it runs, work remains.
            db.execute(
                "UPDATE documents SET status='pending', phase='index', "
                "updated_at=? WHERE id=?",
                (_now(), doc_id),
            )

    def _resolve_printed(self, doc_id: str) -> None:
        """Recompute printed pages from the stored header readings (no OCR)."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT page, layer_candidate, ocr_candidate FROM pages "
                "WHERE document_id=?",
                (doc_id,),
            ).fetchall()
            candidates = {
                r["page"]: [c for c in (r["layer_candidate"], r["ocr_candidate"]) if c]
                for r in rows
            }
            printed = resolve_printed_pages(candidates)
            db.execute(
                "UPDATE pages SET printed_page=NULL, printed_source=NULL "
                "WHERE document_id=?",
                (doc_id,),
            )
            db.executemany(
                "UPDATE pages SET printed_page=?, printed_source=? "
                "WHERE document_id=? AND page=?",
                [(num, src, doc_id, page) for page, (num, src) in printed.items()],
            )

    # -- built-in text sources --------------------------------------------
    def sync_text_sources(self, sources: list[TextSource]) -> dict[str, int]:
        """Index NetAtlas content; unchanged sources are skipped by content hash.

        Only documents with origin 'netatlas' are touched: imported books are
        never modified or removed here.
        """
        counts = {"added": 0, "updated": 0, "removed": 0, "unchanged": 0}
        keep: set[str] = set()
        with self.worker_lock(), self._connect() as db:
            for source in sources:
                doc_id = text_source_id(source.key)
                keep.add(doc_id)
                payload = json.dumps(
                    [
                        source.key,
                        source.title,
                        source.route,
                        source.text,
                        source.sections,
                    ],
                    ensure_ascii=False,
                )
                digest = hashlib.sha256(payload.encode()).hexdigest()
                row = db.execute(
                    "SELECT sha256, status FROM documents WHERE id=?", (doc_id,)
                ).fetchone()
                if row and row["sha256"] == digest and row["status"] == "indexed":
                    counts["unchanged"] += 1
                    continue
                counts["updated" if row else "added"] += 1
                self._store_text_source(db, doc_id, digest, source, exists=bool(row))
            stale = db.execute(
                "SELECT id FROM documents WHERE origin='netatlas' AND "
                "status != 'removed'"
            ).fetchall()
            for row in stale:
                if row["id"] not in keep:
                    db.execute("DELETE FROM chunks WHERE document_id=?", (row["id"],))
                    db.execute(
                        "UPDATE documents SET status='removed', chunk_count=0, "
                        "updated_at=? WHERE id=?",
                        (_now(), row["id"]),
                    )
                    counts["removed"] += 1
        return counts

    def _store_text_source(
        self, db: Any, doc_id: str, digest: str, source: TextSource, *, exists: bool
    ) -> None:
        if source.sections:
            chunks = []
            for route, heading, text in source.sections:
                chunk = chunking.Chunk(
                    text=f"{heading}: {text}",
                    tokens=chunking.estimate_tokens(text),
                    chapter_title=source.title,
                    section_title=heading,
                )
                chunks.append((chunk, route))
        else:
            chunks = [
                (c, None)
                for c in chunking.chunk_markdown(source.text, title=source.title)
            ]
        now = _now()
        size = len(source.text.encode()) + sum(len(s[2]) for s in source.sections)
        if exists:
            db.execute(
                "UPDATE documents SET sha256=?, title=?, category=?, priority=?, "
                "route=?, status='indexed', phase=NULL, error=NULL, size_bytes=?, "
                "chunk_count=?, indexed_at=?, updated_at=? WHERE id=?",
                (
                    digest,
                    source.title,
                    source.category,
                    source.priority,
                    source.route,
                    size,
                    len(chunks),
                    now,
                    now,
                    doc_id,
                ),
            )
        else:
            db.execute(
                "INSERT INTO documents (id, sha256, kind, origin, route, title, "
                "authors, language, category, priority, status, size_bytes, "
                "chunk_count, imported_at, updated_at, indexed_at) VALUES "
                "(?, ?, 'markdown', 'netatlas', ?, ?, '[\"NetAtlas\"]', ?, ?, ?, "
                "'indexed', ?, ?, ?, ?, ?)",
                (
                    doc_id,
                    digest,
                    source.route,
                    source.title,
                    source.language,
                    source.category,
                    source.priority,
                    size,
                    len(chunks),
                    now,
                    now,
                    now,
                ),
            )
        db.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
        db.executemany(
            _INSERT_CHUNK,
            [
                (
                    doc_id,
                    ordinal,
                    c.heading,
                    c.text,
                    c.tokens,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    c.chapter_title,
                    None,
                    c.section_title,
                    None,
                    None,
                    route,
                    json.dumps(sorted(c.flags)),
                    0,
                )
                for ordinal, (c, route) in enumerate(chunks)
            ],
        )

    # -- indexing ----------------------------------------------------------
    def reindex(self, doc_id: str) -> dict[str, Any]:
        """Rebuild chunks from stored pages; never extracts or OCRs again."""
        with self.worker_lock():
            row = self.get(doc_id)
            if row["status"] == "removed" or row["pages_done"] < (
                row["page_count"] or 0
            ):
                raise KnowledgeError("documento ainda não foi extraído")
            self._resolve_printed(doc_id)
            self._index(doc_id)
        return self.get(doc_id)

    def _index(self, doc_id: str) -> None:
        started = time.monotonic()
        with self._connect() as db:
            db.execute(
                "UPDATE documents SET status='processing', phase='index', "
                "updated_at=? WHERE id=?",
                (_now(), doc_id),
            )
            rows = db.execute(
                "SELECT page, text, status, method, printed_page, printed_source "
                "FROM pages WHERE document_id=? ORDER BY page",
                (doc_id,),
            ).fetchall()
        usable = [r for r in rows if r["status"] in {"ok", "sparse"}]
        failed = sum(1 for r in rows if r["status"] == "failed")
        garbled = sum(1 for r in rows if r["status"] == "garbled")
        pages = [
            chunking.Page(
                r["page"],
                r["text"],
                r["printed_page"],
                r["printed_source"],
                r["method"],
            )
            for r in usable
        ]
        chunks = chunking.chunk_pages(pages)
        problems = []
        if failed:
            problems.append(f"{failed} página(s) com falha de extração")
        if garbled:
            problems.append(f"{garbled} página(s) sem texto confiável (OCR ausente)")
        with self._connect() as db:
            db.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
            db.executemany(
                _INSERT_CHUNK,
                [
                    (
                        doc_id,
                        ordinal,
                        c.heading,
                        c.text,
                        c.tokens,
                        c.page_start,
                        c.page_end,
                        c.printed_start,
                        c.printed_end,
                        c.printed_source,
                        c.chapter,
                        c.chapter_title,
                        c.section,
                        c.section_title,
                        c.subsection,
                        c.subsection_title,
                        None,
                        json.dumps(sorted(c.flags)),
                        c.unreadable_lines,
                    )
                    for ordinal, c in enumerate(chunks)
                ],
            )
            db.execute(
                "UPDATE documents SET status=?, phase=NULL, error=?, chunk_count=?, "
                "index_seconds=?, indexed_at=?, updated_at=? WHERE id=?",
                (
                    "partial" if problems else "indexed",
                    "; ".join(problems) or None,
                    len(chunks),
                    round(time.monotonic() - started, 3),
                    _now(),
                    _now(),
                    doc_id,
                ),
            )

    def chunks(self, doc_id: str) -> list[dict[str, Any]]:
        """Chunk metadata for inspection; text stays in the private database."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT ordinal, heading, tokens, page_start, page_end, "
                "printed_start, printed_end, printed_source, chapter, "
                "chapter_title, section, section_title, subsection, "
                "subsection_title, flags, unreadable_lines FROM chunks "
                "WHERE document_id=? ORDER BY ordinal",
                (self._check_id(doc_id),),
            ).fetchall()
        return [dict(row) | {"flags": json.loads(row["flags"])} for row in rows]

    def clear_index(self) -> None:
        """Drop every chunk; extracted pages stay, so reindexing needs no OCR."""
        with self.worker_lock():
            with self._connect() as db:
                db.execute("DELETE FROM chunks")
                db.execute("INSERT INTO chunks_fts(chunks_fts) VALUES ('rebuild')")
                db.execute(
                    "UPDATE documents SET status='pending', phase='index', "
                    "chunk_count=0, indexed_at=NULL, updated_at=? "
                    "WHERE status IN ('indexed', 'partial')",
                    (_now(),),
                )

    def check_index(self) -> dict[str, Any]:
        """Run FTS5's integrity check against the content table."""
        with self._connect() as db:
            try:
                db.execute(
                    "INSERT INTO chunks_fts(chunks_fts, rank) "
                    "VALUES ('integrity-check', 1)"
                )
                ok = True
            except store.sqlite3.DatabaseError:
                ok = False
            total = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return {"ok": ok, "chunks": total}

    def _pause(self, doc_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute(
                "UPDATE documents SET status='pending', updated_at=?, "
                "error='processamento interrompido pelo usuário; será retomado' "
                "WHERE id=?",
                (_now(), doc_id),
            )
        return self.get(doc_id)

    def _fail(self, doc_id: str, message: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute(
                "UPDATE documents SET status='error', error=?, updated_at=? WHERE id=?",
                (message, _now(), doc_id),
            )
        return self.get(doc_id)
