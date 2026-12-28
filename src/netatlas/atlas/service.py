"""Atlas runtime inside the API process: knowledge base, one worker, heavy-work gate.

The assistant is optional. Any failure here leaves the rest of NetAtlas
running: endpoints report the Atlas as unavailable instead of failing startup.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any

from netatlas.atlas import catalog
from netatlas.atlas.documents import KnowledgeBase, KnowledgeError

LOG = logging.getLogger("netatlas.atlas")


class AtlasUnavailable(Exception):
    """The Atlas or its knowledge base is disabled or not usable."""


class Busy(Exception):
    """Another heavy task (indexing, OCR or generation) is running."""


class AtlasService:
    def __init__(self, directory: Path, *, enabled: bool = True) -> None:
        self.enabled = enabled
        self.kb: KnowledgeBase | None = None
        self.error: str | None = None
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
