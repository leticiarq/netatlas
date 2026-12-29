"""Optional semantic search: a small local embedding model over the same chunks.

The model (Granite Embedding 97M Multilingual R2, Apache-2.0, ONNX uint8) only
turns text into vectors; it never writes text. It runs in this process with
ONNX Runtime, reads two local files and opens no connection. Vectors live in
the private knowledge base next to the chunks, addressed by content digest, so
unchanged text is never embedded twice. Comparing a question with ~3,000
vectors takes a few tens of milliseconds in plain Python: no vector database.

Everything here is optional. Without the `semantic` extra, the model files or
the vectors, callers keep the lexical search (see `status`).
"""

from __future__ import annotations

import hashlib
import math
import time
from array import array
from collections.abc import Callable
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from threading import Event, Lock, Timer
from typing import Any, Protocol

from netatlas.atlas.retrieval import (
    ORIGIN_WEIGHT,
    PER_NETATLAS_DOCUMENT,
    Hit,
    NoTerms,
    SearchFilters,
    admit,
    filter_clause,
    fuse,
    hit_from_row,
    plain_excerpt,
    search,
)
from netatlas.atlas.store import chunk_digest

MODEL_ID = "granite-embedding-97m-multilingual-r2"
MODEL_REVISION = "d0638e6c9b1f30388df3fd3187951b547c422883"
MODEL_FILES = {
    "model_quint8_avx2.onnx": (
        "a6022dd8220ea6f6595562a1328ee216f4a94faa55362f2f4747c80f1e78772e"
    ),
    "tokenizer.json": (
        "4f2842d568e2724370aec203652a42ac783c7937f8347a1a2cc7506d71f1582f"
    ),
}
# Chunks average ~300 model tokens; longer ones keep their first 512, which
# bounds the memory of one run. One text per run: batches of 4 long chunks
# peaked at ~600 MiB, single texts at ~400 MiB.
MAX_TOKENS = 512
THREADS = 4
CHECKPOINT = 16  # vectors per commit
IDLE_SECONDS = 120  # the loaded model (~330 MiB) is released after this
MIN_FREE_MB = 700  # below this, loading the model is refused: lexical only
CANDIDATES = 20  # per origin and per kind of search
# Cosine below this is noise for this model: questions about other subjects
# reach at most 0.749 against this base (see retrieval-evaluation.md).
MIN_SIMILARITY = 0.755


NO_VECTORS = "vetores ainda não gerados (netatlas knowledge embed)"


class SemanticUnavailable(Exception):
    """Semantic search cannot run; the message is safe to show."""


class TextEmbedder(Protocol):
    model_id: str

    def encode(self, text: str) -> list[float]: ...


def model_directory(knowledge_dir: Path) -> Path:
    return knowledge_dir / "models" / MODEL_ID


def _missing_dependency() -> str | None:
    for name in ("onnxruntime", "tokenizers", "numpy"):
        if find_spec(name) is None:
            return name
    return None


def _has_avx2(cpuinfo: Path = Path("/proc/cpuinfo")) -> bool:
    try:
        return " avx2" in cpuinfo.read_text()
    except OSError:
        return False


def status(knowledge_dir: Path) -> dict[str, Any]:
    """Whether the model can be loaded, without loading it."""
    reason = None
    folder = model_directory(knowledge_dir)
    if missing := _missing_dependency():
        reason = f"dependência {missing} ausente; instale o extra netatlas[semantic]"
    elif not _has_avx2():
        reason = "o processador não informa AVX2, exigido por este modelo"
    elif any(not (folder / name).is_file() for name in MODEL_FILES):
        reason = "arquivos do modelo de embeddings ausentes"
    return {"available": reason is None, "reason": reason, "model": MODEL_ID}


def _verify(path: Path, expected: str) -> None:
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise SemanticUnavailable(
                f"checksum inesperado em {path.name}; baixe o arquivo novamente"
            )


class Embedder:
    """The ONNX model in this process: text in, unit vector out."""

    model_id = MODEL_ID

    def __init__(self, knowledge_dir: Path) -> None:
        current = status(knowledge_dir)
        if not current["available"]:
            raise SemanticUnavailable(current["reason"])
        folder = model_directory(knowledge_dir)
        for name, digest in MODEL_FILES.items():
            _verify(folder / name, digest)
        import onnxruntime
        from tokenizers import Tokenizer, Truncation

        tokenizer = Tokenizer.from_file(folder / "tokenizer.json")
        tokenizer.truncation = Truncation(MAX_TOKENS)
        tokenizer.padding = None
        self._tokenizer = tokenizer.compile()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = THREADS
        options.inter_op_num_threads = 1
        # Without the arena and spinning, memory and CPU are given back.
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self._session = onnxruntime.InferenceSession(
            str(folder / "model_quint8_avx2.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, text: str) -> list[float]:
        import numpy

        ids = numpy.array([self._tokenizer.encode(text).ids], dtype=numpy.int64)
        output = self._session.run(
            None, {"input_ids": ids, "attention_mask": numpy.ones_like(ids)}
        )[0]
        vector = output[0, 0]  # the model card specifies the first (CLS) token
        return (vector / numpy.linalg.norm(vector)).tolist()


# -- vectors in the knowledge base --------------------------------------------
# Never searched, so never embedded.
_SEARCHABLE = """
  NOT EXISTS (
    SELECT 1 FROM json_each(c.flags) WHERE value IN ('navigation', 'bibliography')
  )
"""


def _chunk_digests(db: Any) -> dict[int, bytes]:
    rows = db.execute(
        f"SELECT c.id, c.heading, c.text FROM chunks c WHERE{_SEARCHABLE}"
    )
    return {row["id"]: chunk_digest(row["heading"], row["text"]) for row in rows}


def coverage(kb: Any, model_id: str = MODEL_ID) -> dict[str, int]:
    """How many searchable chunks have a vector."""
    with kb._connect() as db:
        wanted = set(_chunk_digests(db).values())
        stored = _stored(db, model_id)
    return {"chunks": len(wanted), "embedded": len(wanted & stored)}


def _stored(db: Any, model_id: str) -> set[bytes]:
    rows = db.execute("SELECT digest FROM embeddings WHERE model=?", (model_id,))
    return {row["digest"] for row in rows}


def index_embeddings(
    kb: Any,
    embedder: TextEmbedder,
    *,
    batch: int = CHECKPOINT,
    cancel: Event | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    """Embed chunks without a vector, committing every `batch` texts.

    Safe to interrupt: finished batches stay and are reused by the next run.
    """
    started = time.monotonic()
    model = embedder.model_id
    with kb.worker_lock():
        with kb._connect() as db:
            wanted = _chunk_digests(db)
            stored = _stored(db, model)
        pending = {d: chunk for chunk, d in wanted.items() if d not in stored}
        todo = sorted(pending.items(), key=lambda item: item[1])
        done = 0
        for start in range(0, len(todo), batch):
            if cancel is not None and cancel.is_set():
                break
            rows = []
            for digest, chunk_id in todo[start : start + batch]:
                with kb._connect() as db:
                    row = db.execute(
                        "SELECT heading, text FROM chunks WHERE id=?", (chunk_id,)
                    ).fetchone()
                vector = embedder.encode(f"{row['heading']}\n{row['text']}")
                rows.append((digest, model, array("f", vector).tobytes()))
            with kb._connect() as db:
                db.executemany("INSERT OR REPLACE INTO embeddings VALUES (?,?,?)", rows)
            done += len(rows)
            if progress:
                progress(done, len(todo))
        removed = 0
        if done == len(todo):
            # Texts that changed or left the base; other models' vectors too.
            keep = set(wanted.values())
            with kb._connect() as db:
                stale = [
                    (row["digest"], row["model"])
                    for row in db.execute("SELECT digest, model FROM embeddings")
                    if row["digest"] not in keep or row["model"] != model
                ]
                db.executemany(
                    "DELETE FROM embeddings WHERE digest=? AND model=?", stale
                )
            removed = len(stale)
    return {
        "model": model,
        "chunks": len(set(wanted.values())),
        "reused": len(set(wanted.values()) & stored),
        "embedded": done,
        "pending": len(todo) - done,
        "removed": removed,
        "seconds": round(time.monotonic() - started, 1),
    }


class SemanticIndex:
    """Vectors in memory (~4.5 MB), reloaded when the base changes."""

    def __init__(self, model_id: str = MODEL_ID) -> None:
        self.model_id = model_id
        self._stamp: tuple[Any, ...] | None = None
        self._vectors: dict[int, array] = {}
        self._lock = Lock()

    def vectors(self, db: Any) -> dict[int, array]:
        stamp = tuple(
            db.execute(
                "SELECT (SELECT COUNT(*) FROM embeddings), "
                "(SELECT COUNT(*) FROM chunks), (SELECT MAX(id) FROM chunks), "
                "(SELECT MAX(indexed_at) FROM documents)"
            ).fetchone()
        )
        with self._lock:
            if stamp != self._stamp:
                stored = {
                    row["digest"]: array("f", row["vector"])
                    for row in db.execute(
                        "SELECT digest, vector FROM embeddings WHERE model=?",
                        (self.model_id,),
                    )
                }
                self._vectors = {
                    chunk: stored[digest]
                    for chunk, digest in _chunk_digests(db).items()
                    if digest in stored
                }
                self._stamp = stamp
            return self._vectors


_ROWS = """
SELECT c.*, d.title AS document_title, d.authors, d.edition, d.category, d.kind,
       d.route AS document_route, d.origin, d.priority, NULL AS snippet
FROM chunks c JOIN documents d ON d.id = c.document_id
"""


def semantic_search(
    kb: Any,
    question: str,
    index: SemanticIndex,
    embedder: TextEmbedder,
    *,
    limit: int = CANDIDATES,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    """Chunks closest in meaning to the question, above the noise floor.

    Up to `limit` from each origin: short NetAtlas texts score systematically
    higher than book pages, so one shared cut would leave the book out.
    Exercises and interviews mention subjects without explaining them, so they
    are left to the lexical search.
    """
    clause, params = filter_clause(filters or SearchFilters())
    query = array("f", embedder.encode(question))
    with kb._connect() as db:
        vectors = index.vectors(db)
        allowed = db.execute(
            "SELECT c.id, d.origin FROM chunks c "
            "JOIN documents d ON d.id = c.document_id "
            "WHERE d.enabled = 1 AND d.status IN ('indexed', 'partial') "
            "AND NOT EXISTS (SELECT 1 FROM json_each(c.flags) "
            f"WHERE value IN ('exercise', 'interview')){clause}",
            params,
        ).fetchall()
        scored = sorted(
            (
                (math.sumprod(query, vectors[row["id"]]), row["id"], row["origin"])
                for row in allowed
                if row["id"] in vectors
            ),
            reverse=True,
        )
        best: list[tuple[float, int]] = []
        taken: dict[str, int] = {}
        for score, chunk, origin in scored:
            if score < MIN_SIMILARITY:
                break
            if taken.get(origin, 0) < limit:
                taken[origin] = taken.get(origin, 0) + 1
                best.append((score, chunk))
        marks = ",".join("?" * len(best))
        rows = {
            row["id"]: row
            for row in db.execute(
                f"{_ROWS} WHERE c.id IN ({marks})", [chunk for _, chunk in best]
            )
        }
    return [_semantic_hit(rows[chunk], score) for score, chunk in best]


def _semantic_hit(row: Any, score: float) -> Hit:
    hit = hit_from_row(row, score)
    text = hit.text
    if hit.origin == "netatlas":
        text = plain_excerpt(text)
    cut = text if len(text) <= 280 else text[:280].rsplit(" ", 1)[0] + "…"
    return replace(
        hit, similarity=round(score, 4), excerpt=[{"text": cut, "match": False}]
    )


def hybrid_search(
    kb: Any,
    question: str,
    index: SemanticIndex,
    embedder: TextEmbedder,
    *,
    limit: int = 6,
    token_budget: int | None = None,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    """Lexical and semantic rankings combined by reciprocal rank fusion.

    Positions are counted within each origin (book, NetAtlas): neither BM25
    nor cosine is comparable between them. Relevance still decides the order;
    there is no fixed share for either.
    """
    try:
        lexical = search(kb, question, limit=CANDIDATES, filters=filters)
    except NoTerms:
        lexical = []  # meaning may still find something
    semantic = semantic_search(kb, question, index, embedder, filters=filters)
    similarity = {hit.chunk_id: hit.similarity for hit in semantic}
    hits: list[Hit] = []
    used = 0
    per_document: dict[str, int] = {}
    for hit in fuse(
        *(
            [hit for hit in ranking if hit.origin == origin]
            for ranking in (lexical, semantic)
            for origin in ORIGIN_WEIGHT
        ),
        limit=4 * CANDIDATES,
    ):
        count = per_document.get(hit.document_id, 0)
        if hit.origin != "import" and count >= PER_NETATLAS_DOCUMENT:
            continue
        if not admit(hits, hit.text, hit.tokens, used, token_budget):
            continue
        hits.append(replace(hit, similarity=similarity.get(hit.chunk_id)))
        used += hit.tokens
        per_document[hit.document_id] = count + 1
        if len(hits) >= limit:
            break
    return hits


class SemanticSearch:
    """Loads the model on demand and releases it when idle or short of memory."""

    def __init__(
        self,
        knowledge_dir: Path,
        *,
        load: Callable[[], TextEmbedder] | None = None,
        memory: Callable[[], int | None] | None = None,
        idle_seconds: float = IDLE_SECONDS,
    ) -> None:
        self.directory = knowledge_dir
        self._load = load or (lambda: Embedder(knowledge_dir))
        self._custom = load is not None
        self._memory = memory or (lambda: None)
        self._idle = idle_seconds
        self._embedder: TextEmbedder | None = None
        self._timer: Timer | None = None
        self._lock = Lock()
        self.index = SemanticIndex()

    @property
    def loaded(self) -> bool:
        return self._embedder is not None

    def status(self, kb: Any) -> dict[str, Any]:
        state = (
            {"available": True, "reason": None, "model": MODEL_ID}
            if self._custom
            else status(self.directory)
        )
        count = coverage(kb, self.index.model_id)
        if state["available"] and not count["embedded"]:
            state.update(
                available=False,
                reason=NO_VECTORS,
            )
        return {**state, **count, "loaded": self.loaded}

    def search(self, kb: Any, question: str, **options: Any) -> list[Hit]:
        """Hybrid results; raises SemanticUnavailable when only text search can run."""
        with self._lock:
            if self._embedder is None:
                with kb._connect() as db:
                    if not db.execute("SELECT 1 FROM embeddings LIMIT 1").fetchone():
                        raise SemanticUnavailable(NO_VECTORS)
                free = self._memory()
                if free is not None and free < MIN_FREE_MB:
                    raise SemanticUnavailable("memória livre insuficiente no momento")
                self._embedder = self._load()
                self.index.model_id = self._embedder.model_id
            self._restart_timer()
            return hybrid_search(kb, question, self.index, self._embedder, **options)

    def embedder(self) -> TextEmbedder:
        """The loaded model, for evaluations; raises SemanticUnavailable."""
        with self._lock:
            if self._embedder is None:
                self._embedder = self._load()
            return self._embedder

    def _restart_timer(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
        self._timer = Timer(self._idle, self.release)
        self._timer.daemon = True
        self._timer.start()

    def release(self) -> None:
        """Free the model and return its pages to the system."""
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            if self._embedder is None:
                return
            self._embedder = None
            _trim_memory()


def _trim_memory() -> None:
    import ctypes
    import gc

    gc.collect()
    try:  # glibc only: without it the freed heap may stay with the process
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass
