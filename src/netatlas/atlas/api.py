"""REST routes for the Atlas knowledge base (query mode works without any model).

Private documents are never served: responses carry metadata, locations and
short excerpts only. Document ids are validated before any lookup.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.concurrency import run_in_threadpool

from netatlas.api_schemas import Result
from netatlas.atlas import catalog
from netatlas.atlas.cli import location
from netatlas.atlas.documents import KnowledgeError
from netatlas.atlas.rag import diagnostic_fields
from netatlas.atlas.retrieval import QueryError, SearchFilters, search
from netatlas.atlas.service import AtlasService, AtlasUnavailable, Busy
from netatlas.atlas.tools import recommend

DocumentId = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]
HexId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SearchRequest(_Input):
    question: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=8, ge=1, le=20)
    chapter: int | None = Field(default=None, ge=1, le=99)
    category: str | None = Field(default=None, max_length=50, pattern=r"^[a-z0-9-]+$")
    document_ids: list[HexId] | None = Field(default=None, max_length=20)


class Diagnostic(_Input):
    kind: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9_-]+$")
    data: dict[str, Any]


class ChatRequest(_Input):
    message: str = Field(min_length=1, max_length=500)
    conversation_id: HexId | None = None
    diagnostic: Diagnostic | None = None
    # Route of the article or protocol page the question was asked from.
    content: str | None = Field(default=None, max_length=120)


class AnswerRequest(_Input):
    question: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=8, ge=1, le=20)
    # Route of the article or protocol page the question was asked from.
    content: str | None = Field(default=None, max_length=120)
    diagnostic: Diagnostic | None = None


class EnabledRequest(_Input):
    enabled: bool


class ConfirmRequest(_Input):
    confirm: bool


def public_hit(hit: Any) -> dict[str, Any]:
    """A search result without the chunk text: location, excerpt and flags."""
    return {
        "chunk_id": hit.chunk_id,
        "document_id": hit.document_id,
        "kind": hit.kind,
        "category": hit.category,
        "authors": hit.authors,
        "location": location(hit),
        "excerpt": hit.excerpt,
        "flags": hit.flags,
        "score": hit.score,
    }


def build_router(get_service: Callable[[], AtlasService]) -> APIRouter:
    """Routes resolve the service per request; it is created at app startup."""
    router = APIRouter(prefix="/atlas", tags=["atlas"])

    def kb() -> Any:
        try:
            return get_service().require()
        except AtlasUnavailable as exc:
            raise HTTPException(503, str(exc)) from None

    def guarded(call: Any) -> Any:
        try:
            return call()
        except KnowledgeError as exc:
            message = str(exc)
            code = 404 if "não encontrado" in message else 409
            raise HTTPException(code, message) from None
        except Busy as exc:
            raise HTTPException(409, str(exc)) from None

    @router.get("/status", response_model=Result, summary="Estado do Atlas")
    def status() -> Result:
        service = get_service()
        data: dict[str, Any] = {
            "enabled": service.enabled,
            "knowledge": {"available": service.kb is not None, "error": service.error},
            "job": service.status_job(),
            # Text generation exists only when a provider was configured.
            "ai": {"configured": service.client is not None},
            "semantic": {"available": False, "reason": "busca semântica desativada"},
        }
        if service.kb is not None:
            if service.semantic is not None:
                data["semantic"] = service.semantic.status(service.kb)
            documents = [
                d for d in service.kb.list_documents() if d["status"] != "removed"
            ]
            data["knowledge"].update(
                documents=len(documents),
                imported=sum(1 for d in documents if d["origin"] == "import"),
                builtin=sum(1 for d in documents if d["origin"] == "netatlas"),
                chunks=sum(d["chunk_count"] for d in documents if d["enabled"]),
                searchable=sum(
                    1
                    for d in documents
                    if d["enabled"] and d["status"] in {"indexed", "partial"}
                ),
            )
        return Result(data=data)

    @router.get("/knowledge/documents", response_model=Result)
    def documents() -> Result:
        return Result(
            data=[d for d in kb().list_documents() if d["status"] != "removed"]
        )

    @router.get("/knowledge/documents/{doc_id}", response_model=Result)
    def document(doc_id: DocumentId) -> Result:
        base = kb()

        def detail() -> dict[str, Any]:
            pages = base.pages(doc_id)
            return {
                "document": base.get(doc_id),
                "pages": {
                    "processed": len(pages),
                    "by_method": dict(Counter(p["method"] for p in pages)),
                    "by_status": dict(Counter(p["status"] for p in pages)),
                    "printed_page": dict(
                        Counter(p["printed_source"] or "unknown" for p in pages)
                    ),
                    "with_unreadable_lines": sum(1 for p in pages if p["noise_lines"]),
                },
                "errors": base.page_errors(doc_id)[:200],
            }

        return Result(data=guarded(detail))

    @router.put("/knowledge/documents/{doc_id}/enabled", response_model=Result)
    def toggle(doc_id: DocumentId, body: EnabledRequest) -> Result:
        base = kb()
        guarded(lambda: base.set_enabled(doc_id, body.enabled))
        return Result(data=base.get(doc_id))

    @router.post(
        "/knowledge/documents/{doc_id}/reindex",
        response_model=Result,
        status_code=202,
        summary="Recriar trechos a partir das páginas extraídas (sem OCR)",
    )
    def reindex(doc_id: DocumentId) -> Result:
        kb()
        return Result(data=guarded(lambda: get_service().start_job(doc_id, "reindex")))

    @router.post(
        "/knowledge/documents/{doc_id}/process",
        response_model=Result,
        status_code=202,
        summary="Retomar a extração página a página",
    )
    def process(doc_id: DocumentId) -> Result:
        kb()
        return Result(data=guarded(lambda: get_service().start_job(doc_id, "process")))

    @router.post("/knowledge/job/cancel", response_model=Result)
    def cancel() -> Result:
        return Result(data=get_service().cancel_job())

    @router.post(
        "/knowledge/documents/{doc_id}/remove",
        response_model=Result,
        summary="Remover cópia privada e índice (o arquivo original não é tocado)",
    )
    def remove(doc_id: DocumentId, body: ConfirmRequest) -> Result:
        base = kb()
        if not body.confirm:
            raise HTTPException(400, "confirmação necessária")
        if base.get(doc_id)["origin"] != "import":
            raise HTTPException(409, "conteúdo do NetAtlas: desative em vez de remover")
        guarded(lambda: base.remove(doc_id))
        return Result(data=base.get(doc_id))

    @router.post("/knowledge/index/clear", response_model=Result)
    def clear(body: ConfirmRequest) -> Result:
        base = kb()
        if not body.confirm:
            raise HTTPException(400, "confirmação necessária")
        guarded(base.clear_index)
        get_service().sync_builtin()
        return Result(data=base.check_index())

    @router.get("/knowledge/index/check", response_model=Result)
    def check() -> Result:
        return Result(data=kb().check_index())

    @router.post("/knowledge/sync", response_model=Result)
    def sync() -> Result:
        kb()
        counts = get_service().sync_builtin()
        if counts is None:
            raise HTTPException(409, "processamento em andamento; tente mais tarde")
        return Result(data=counts)

    @router.post(
        "/knowledge/search",
        response_model=Result,
        summary="Pesquisa textual (FTS5) na base, sem modelo algum",
    )
    def find(body: SearchRequest) -> Result:
        base = kb()
        try:
            hits = search(
                base,
                body.question,
                limit=body.limit,
                filters=SearchFilters(
                    document_ids=body.document_ids,
                    chapter=body.chapter,
                    category=body.category,
                ),
            )
        except QueryError as exc:
            raise HTTPException(422, str(exc)) from None
        return Result(
            data={
                "mode": "consulta",
                "results": [public_hit(h) for h in hits],
                "recommendations": recommend(body.question),
            }
        )

    @router.post(
        "/knowledge/answer",
        response_model=Result,
        summary="Atlas Conhecimento: resposta estruturada com conteúdos existentes",
    )
    def answer(body: AnswerRequest) -> Result:
        kb()
        page = _study_page(body.content)
        try:
            found = get_service().answer(
                body.question,
                limit=body.limit,
                page=page,
                diagnostic=_shared(body.diagnostic) if body.diagnostic else None,
            )
        except QueryError as exc:
            raise HTTPException(422, str(exc)) from None
        return Result(
            data={
                "mode": "conhecimento",
                "answer": found["answer"],
                "results": [public_hit(h) for h in found["hits"]],
                "retrieval": found["retrieval"],
            }
        )

    # -- Atlas IA (optional) ------------------------------------------------------
    @router.get("/model", response_model=Result, summary="Disponibilidade do Atlas IA")
    def model() -> Result:
        return Result(data=get_service().model_status())

    @router.post(
        "/diagnostic/preview",
        response_model=Result,
        summary="Campos de um diagnóstico que seriam compartilhados com o Atlas",
    )
    def preview(body: Diagnostic) -> Result:
        return Result(data=_shared(body))

    @router.post(
        "/chat",
        summary="Atlas IA (opcional): resposta gerada com fontes verificadas",
        response_class=StreamingResponse,
    )
    def chat(body: ChatRequest) -> StreamingResponse:
        service = get_service()
        page = _study_page(body.content)
        try:
            first, events = service.chat(
                body.message,
                conversation_id=body.conversation_id,
                diagnostic=_shared(body.diagnostic) if body.diagnostic else None,
                content=page,
            )
        except AtlasUnavailable as exc:
            raise HTTPException(503, str(exc)) from None
        except Busy as exc:
            raise HTTPException(409, str(exc)) from None

        async def lines() -> Any:
            try:
                yield json.dumps(first, ensure_ascii=False) + "\n"
                while True:
                    event = await run_in_threadpool(next, events, None)
                    if event is None:
                        break
                    yield json.dumps(event, ensure_ascii=False) + "\n"
            finally:
                # Client gone or stream finished: stop the model and free the
                # lock (the generator's finally runs once it sees the cancel).
                service.cancel_generation()
                try:
                    await run_in_threadpool(events.close)  # type: ignore[attr-defined]
                except ValueError:
                    pass  # still running in a worker; it stops at the next token

        return StreamingResponse(lines(), media_type="application/x-ndjson")

    @router.post("/chat/cancel", response_model=Result, summary="Cancelar a resposta")
    def cancel_chat() -> Result:
        return Result(data={"cancelled": get_service().cancel_generation()})

    @router.delete("/conversations/{conversation_id}", response_model=Result)
    def forget(conversation_id: DocumentId) -> Result:
        return Result(
            data={"removed": get_service().conversations.drop(conversation_id)}
        )

    return router


def _study_page(route: str | None) -> dict[str, str] | None:
    if not route:
        return None
    page = catalog.study_page(route)
    if page is None:
        raise HTTPException(422, "conteúdo educacional desconhecido")
    return page


def _shared(diagnostic: Diagnostic | None) -> dict[str, Any]:
    assert diagnostic is not None
    return {"kind": diagnostic.kind, "data": diagnostic_fields(diagnostic.data) or {}}
