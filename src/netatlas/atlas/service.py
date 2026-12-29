"""Atlas runtime inside the API process: knowledge base, one worker, heavy-work gate.

The assistant is optional. Any failure here leaves the rest of NetAtlas
running: endpoints report the Atlas as unavailable instead of failing startup.
"""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any

from netatlas.atlas import answers, catalog, rag
from netatlas.atlas.documents import KnowledgeBase, KnowledgeError
from netatlas.atlas.llm import AnswerProvider, Cancelled, ModelUnavailable
from netatlas.atlas.retrieval import Hit, QueryError, search
from netatlas.atlas.semantic import SemanticSearch, SemanticUnavailable

LOG = logging.getLogger("netatlas.atlas")


class AtlasUnavailable(Exception):
    """The Atlas or its knowledge base is disabled or not usable."""


class Busy(Exception):
    """Another heavy task (indexing, OCR or generation) is running."""


# Measured on the reference notebook: the model process holds ~2.4 GB after
# loading and up to ~3.4 GB was seen before an OOM kill under memory pressure
# from other programs. Loading it with less free memory risks the kernel
# killing some process, not necessarily Ollama.
MIN_FREE_TO_LOAD_MB = 3000
# With the model loaded, llama-server also keeps earlier prompts in RAM
# (about 250 MiB each, up to 8 GiB by default in Ollama 0.40.14); below this
# margin the model is unloaded first, which releases that cache.
MIN_FREE_LOADED_MB = 1500
# Ollama answers the unload before the model process exits (about 1 s later).
RELEASE_WAIT_SECONDS = 5.0


def available_memory_mb(meminfo: Path = Path("/proc/meminfo")) -> int | None:
    """MemAvailable in MiB, or None where /proc/meminfo does not exist."""
    try:
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def ensure_memory(
    client: AnswerProvider, memory: Callable[[], int | None] | None = None
) -> None:
    """Refuse a generation that could exhaust RAM; release the model first.

    Raises AtlasUnavailable with a message that points to query mode.
    """
    memory = memory or available_memory_mb
    free = memory()
    if free is None:
        return
    loaded = bool(client.status().get("loaded"))
    needed = MIN_FREE_LOADED_MB if loaded else MIN_FREE_TO_LOAD_MB
    if loaded and free < needed:
        LOG.info("atlas_release_model free_mb=%d", free)
        client.unload()
        needed = MIN_FREE_TO_LOAD_MB
        deadline = time.monotonic() + RELEASE_WAIT_SECONDS
        while (free := memory() or 0) < needed and time.monotonic() < deadline:
            time.sleep(0.25)
    if free < needed:
        LOG.warning("atlas_low_memory free_mb=%d needed_mb=%d", free, needed)
        raise AtlasUnavailable(
            f"memória disponível insuficiente para o modelo local "
            f"({free / 1024:.1f} GB livres; são necessários cerca de "
            f"{needed / 1024:.1f} GB). Feche outros programas ou use o "
            "Atlas Conhecimento"
        )


def find(
    kb: KnowledgeBase, question: str, semantic: SemanticSearch | None, *, limit: int
) -> tuple[list[Hit], dict[str, Any]]:
    """Hybrid results when the semantic index can run, else lexical ones."""
    reason = "busca semântica desativada"
    if semantic is not None:
        try:
            return semantic.search(kb, question, limit=limit), {
                "mode": "hibrida",
                "reason": None,
            }
        except SemanticUnavailable as exc:
            reason = str(exc)
        except QueryError:
            raise
        except Exception as exc:  # noqa: BLE001 - the text search must survive
            LOG.error("atlas_semantic_failed category=%s", type(exc).__name__)
            reason = "falha na busca semântica"
    hits = search(kb, question, limit=limit)
    return hits, {"mode": "textual", "reason": reason}


def knowledge_answer(
    kb: KnowledgeBase,
    question: str,
    semantic: SemanticSearch | None,
    *,
    limit: int = 8,
    page: dict[str, str] | None = None,
    diagnostic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """A structured answer from existing content; never calls a generator."""
    started = time.monotonic()
    category = None
    if diagnostic:
        question, category = rag.diagnostic_query(diagnostic), "interpretacao"
    query = question
    if page and not rag.has_technical_term(question):
        query = page["title"]  # "explique este conteúdo"
    hits, retrieval = find(kb, query, semantic, limit=limit)
    found = answers.compose(
        question,
        hits,
        page=page,
        category=category,
        semantic=retrieval["mode"] == "hibrida",
    )
    retrieval["seconds"] = round(time.monotonic() - started, 3)
    return {"answer": found, "hits": hits, "retrieval": retrieval}


class AtlasService:
    def __init__(
        self,
        directory: Path,
        *,
        enabled: bool = True,
        client: AnswerProvider | None = None,
        semantic: SemanticSearch | None = None,
    ) -> None:
        self.enabled = enabled
        self.kb: KnowledgeBase | None = None
        self.error: str | None = None
        # Optional: None means lexical search only.
        self.semantic = semantic
        # Atlas IA: None (the default) means no text generation at all.
        self.client = client
        self.conversations = rag.Conversations()
        self.generation: Event | None = None
        self.memory = available_memory_mb  # replaceable in tests
        # OCR/indexing and model generation never run at the same time.
        self.heavy = Lock()
        self.cancel = Event()
        self.job: dict[str, Any] | None = None
        self._job_lock = Lock()
        if not enabled:
            return
        try:
            self.kb = KnowledgeBase(directory)
            self.kb.recover_interrupted()
        except KnowledgeError as exc:
            self.error = str(exc)
            LOG.warning("atlas_unavailable category=knowledge")
            return
        self.sync_builtin()

    def require(self) -> KnowledgeBase:
        if not self.enabled:
            raise AtlasUnavailable("Atlas desativado nesta instalação")
        if self.kb is None:
            raise AtlasUnavailable(self.error or "base de conhecimento indisponível")
        return self.kb

    def sync_builtin(self) -> dict[str, int] | None:
        """Index NetAtlas articles; skipped while a CLI worker holds the base."""
        kb = self.require()
        try:
            return kb.sync_text_sources(catalog.builtin_sources())
        except KnowledgeError:
            LOG.info("atlas_sync_deferred reason=worker_busy")
            return None

    # -- background document jobs ------------------------------------------
    def start_job(self, doc_id: str, kind: str) -> dict[str, Any]:
        kb = self.require()
        kb.get(doc_id)  # validates the id and existence before starting
        with self._job_lock:
            if self.job and self.job["running"]:
                raise Busy("já existe um processamento em andamento")
            if not self.heavy.acquire(blocking=False):
                raise Busy("o modelo está gerando uma resposta; tente novamente")
            if self.client is not None:
                self.client.unload()  # OCR and the model never share the memory
            self.cancel.clear()
            self.job = {
                "document_id": doc_id,
                "kind": kind,
                "running": True,
                "done": None,
                "total": None,
                "started_at": time.time(),
                "error": None,
            }
            Thread(
                target=self._run, args=(kb, doc_id, kind), daemon=True, name="atlas-job"
            ).start()
            return dict(self.job)

    def _run(self, kb: KnowledgeBase, doc_id: str, kind: str) -> None:
        def progress(done: int, total: int) -> None:
            assert self.job is not None
            self.job["done"], self.job["total"] = done, total

        try:
            os.nice(10)  # Linux: applies to this thread and the OCR it spawns
            if kind == "reindex":
                kb.reindex(doc_id)
            else:
                kb.process(doc_id, cancel=self.cancel, progress=progress)
        except KnowledgeError as exc:
            assert self.job is not None
            self.job["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - never let the thread die silently
            assert self.job is not None
            self.job["error"] = "falha interna no processamento"
            LOG.error("atlas_job_failed category=%s", type(exc).__name__)
        finally:
            assert self.job is not None
            self.job["running"] = False
            self.heavy.release()

    def cancel_job(self) -> dict[str, Any] | None:
        if self.job and self.job["running"]:
            self.cancel.set()
        return self.status_job()

    def status_job(self) -> dict[str, Any] | None:
        return dict(self.job) if self.job else None

    # -- Atlas Conhecimento (no text generation) ------------------------------
    def answer(self, question: str, **options: Any) -> dict[str, Any]:
        return knowledge_answer(self.require(), question, self.semantic, **options)

    # -- Atlas IA (optional provider; off by default) ------------------------
    def model_status(self) -> dict[str, Any]:
        if self.client is None:
            return {"available": False, "reason": "nenhum provedor de IA configurado"}
        return self.client.status()

    def chat(
        self,
        message: str,
        *,
        conversation_id: str | None,
        diagnostic: dict[str, Any] | None = None,
        content: dict[str, str] | None = None,
    ) -> tuple[dict[str, Any], Iterator[dict[str, Any]]]:
        """One generation at a time; never alongside OCR or indexing.

        Raises Busy or AtlasUnavailable before the first event; later failures
        become an "error" event so the stream always ends cleanly. Returns the
        first event and the started generator, whose ``finally`` releases the
        lock even when the client goes away before reading anything else.
        """
        kb = self.require()
        if self.client is None:
            raise AtlasUnavailable("Atlas IA não configurado; use o Atlas Conhecimento")
        if not self.heavy.acquire(blocking=False):
            raise Busy("o Atlas está ocupado com outra resposta ou um processamento")
        try:
            self._check_memory()
        except AtlasUnavailable:
            self.heavy.release()
            raise
        cancel = Event()
        self.generation = cancel
        conversation = self.conversations.get_or_create(conversation_id)
        events = self._chat(kb, conversation, message, diagnostic, content, cancel)
        return next(events), events

    def _chat(
        self,
        kb: KnowledgeBase,
        conversation: rag.Conversation,
        message: str,
        diagnostic: dict[str, Any] | None,
        content: dict[str, str] | None,
        cancel: Event,
    ) -> Iterator[dict[str, Any]]:
        assert self.client is not None
        try:
            yield {"type": "start", "conversation_id": conversation.id}
            yield from rag.answer_events(
                kb,
                self.client,
                conversation,
                message,
                diagnostic=diagnostic,
                content=content,
                cancel=cancel,
            )
        except Cancelled:
            yield {"type": "cancelled", "message": "resposta cancelada"}
        except ModelUnavailable as exc:
            yield {"type": "error", "message": str(exc)}
        except TimeoutError:
            yield {"type": "error", "message": "tempo limite do modelo esgotado"}
        except Exception as exc:  # noqa: BLE001 - the stream must end cleanly
            LOG.error("atlas_chat_failed category=%s", type(exc).__name__)
            yield {"type": "error", "message": "falha interna ao gerar a resposta"}
        finally:
            self.generation = None
            self.heavy.release()

    def _check_memory(self) -> None:
        assert self.client is not None
        ensure_memory(self.client, self.memory)

    def cancel_generation(self) -> bool:
        current = self.generation
        if current is None:
            return False
        current.set()
        return True
