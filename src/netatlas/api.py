"""FastAPI adapter over the existing engine; no arbitrary commands or file paths."""

import base64
import binascii
import json
import logging
import os
import sqlite3
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import asdict
from pathlib import Path
from threading import Lock
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.datastructures import Headers
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response
from starlette.staticfiles import StaticFiles

from netatlas import (
    addressing,
    diagnostics,
    discovery,
    monitoring,
    packets,
    protocols,
    routing,
)
from netatlas.api_schemas import (
    AddressRequest,
    CIDRRequest,
    Destination,
    Error,
    MonitorRequest,
    PacketRequest,
    Page,
    ProtocolRequest,
    Result,
    SubnetRequest,
    TraceRequest,
    VLSMRequest,
)
from netatlas.api_settings import Settings
from netatlas.atlas.api import build_router as build_atlas_router
from netatlas.atlas.llm import OllamaClient
from netatlas.atlas.semantic import SemanticSearch
from netatlas.atlas.service import AtlasService, available_memory_mb
from netatlas.dns_protocol import dns_check
from netatlas.interfaces import DiagnosticsError, default_gateway, list_interfaces
from netatlas.inventory import _save as save_inventory
from netatlas.monitor_config import MonitorConfig, parse_config
from netatlas.monitor_store import load_state, locked, read_json, save_state
from netatlas.persistence import Store
from netatlas.protocol_support import validate_host

LOG = logging.getLogger("netatlas.api")
WEB_DIST = Path(__file__).parent / "web" / "dist"
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1_000_000)]


class APIAccessCORS(CORSMiddleware):
    """Preserve the API error envelope on rejected CORS preflights."""

    def preflight_response(self, request_headers: Headers) -> Response:
        response = super().preflight_response(request_headers)
        if response.status_code == 400:
            headers = {
                key: value
                for key, value in response.headers.items()
                if key not in {"content-length", "content-type"}
            }
            return JSONResponse(
                {"error": "preflight CORS não autorizado"},
                status_code=400,
                headers=headers,
            )
        return response


class RequestBoundary:
    """Global bounded admission before JSON parsing, with a body read deadline."""

    def __init__(self, app: Any, settings: Settings) -> None:
        self.app, self.settings = app, settings
        self.window, self.count, self.active = time.monotonic(), 0, 0

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        import asyncio
        import secrets

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope["headers"])

        async def reject(status: int, message: str) -> None:
            # Boundary rejections occur before CORSMiddleware; let an explicitly
            # allowed frontend read them without opening access to other origins.
            cors_headers = {}
            origin = headers.get(b"origin", b"").decode("latin-1")
            if origin in self.settings.cors_origins:
                cors_headers = {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
            await JSONResponse(
                {"error": message}, status_code=status, headers=cors_headers
            )(scope, receive, send)

        # One global bucket: untrusted forwarded IPs cannot create unbounded buckets.
        now = time.monotonic()
        if now - self.window >= 60:
            self.window, self.count = now, 0
        self.count += 1
        if self.count > self.settings.requests_per_minute:
            await reject(429, "limite de requisições atingido")
            return
        supplied = headers.get(b"authorization", b"")
        expected = ("Bearer " + self.settings.token.get_secret_value()).encode()
        preflight = (
            bool(self.settings.cors_origins)
            and scope.get("method") == "OPTIONS"
            and b"origin" in headers
            and b"access-control-request-method" in headers
        )
        public_ui = scope.get("method") in {"GET", "HEAD"} and scope["path"].startswith(
            "/ui/"
        )
        # Docs and OpenAPI contain no private state. Every other path authenticates
        # before buffering a body, including nonexistent paths.
        if (
            scope["path"]
            not in {
                "/docs",
                "/openapi.json",
                "/docs/oauth2-redirect",
            }
            and not preflight
            and not public_ui
            and not secrets.compare_digest(supplied, expected)
        ):
            await reject(401, "autenticação necessária")
            return
        client = scope.get("client")
        if (
            not self.settings.allow_remote
            and client
            and client[0] not in {"127.0.0.1", "::1"}
        ):
            await reject(403, "acesso remoto desabilitado")
            return
        if self.active >= 8:
            await reject(503, "capacidade de requisições esgotada")
            return
        self.active += 1
        try:
            body = bytearray()
            try:
                async with asyncio.timeout(5):
                    while True:
                        message = await receive()
                        if message["type"] == "http.disconnect":
                            return
                        body.extend(message.get("body", b""))
                        if len(body) > self.settings.max_body_bytes:
                            await reject(413, "corpo excede limite")
                            return
                        if not message.get("more_body", False):
                            break
            except TimeoutError:
                await reject(408, "tempo de envio esgotado")
                return
            delivered = False

            async def buffered() -> dict[str, Any]:
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False,
                    }
                return await receive()

            started = False

            async def safe_send(message: dict[str, Any]) -> None:
                nonlocal started
                if message["type"] == "http.response.start":
                    started = True
                    security_headers = message.setdefault("headers", [])
                    security_headers.extend(
                        [
                            (b"x-content-type-options", b"nosniff"),
                            (b"referrer-policy", b"no-referrer"),
                            (b"cache-control", b"no-store"),
                        ]
                    )
                    # Swagger uses its own CDN/inline bootstrap. Scope the strict
                    # self-only policy to the bundled UI, preserving M07 docs.
                    if scope["path"].startswith("/ui/"):
                        security_headers.append(
                            (
                                b"content-security-policy",
                                (
                                    b"default-src 'self'; "
                                    b"script-src 'self'; "
                                    b"style-src 'self'; "
                                    b"connect-src 'self'; "
                                    b"img-src 'self' data:; "
                                    b"object-src 'none'; "
                                    b"base-uri 'none'; "
                                    b"form-action 'self'; "
                                    b"frame-ancestors 'none'"
                                ),
                            ),
                        )
                await send(message)

            try:
                await self.app(scope, buffered, safe_send)
            except Exception as exc:
                # Do not let Uvicorn emit traceback text containing engine data.
                LOG.error("request_failed category=%s", type(exc).__name__)
                if not started:
                    await reject(500, "falha interna")
        finally:
            self.active -= 1


class Backend:
    """Serialize engine work; commit results and projections atomically."""

    def __init__(self, settings: Settings, store: Store) -> None:
        self.settings, self.store = settings, store
        self.busy = Lock()

    @contextmanager
    def operation(self) -> Iterator[None]:
        if not self.busy.acquire(blocking=False):
            raise HTTPException(409, "operação já em execução")
        try:
            yield
        finally:
            self.busy.release()

    def execute(self, kind: str, call: Callable[[], Any]) -> Result:
        with self.operation():
            # Engine flows contain endpoint tuples. Normalize through JSON at
            # the transport boundary, preserving exact Python integers and the
            # same shape already used by the CLI and SQLite serializer.
            data = json.loads(json.dumps(call(), allow_nan=False))
            result = Result(data=data)
            with self.store.transaction() as db:
                self.store.put(db, "diagnostics", {"kind": kind, "result": data})
            return result

    def config(self, raw: dict[str, Any]) -> MonitorConfig:
        config = parse_config(raw)
        # Cap one cycle's worst-case work, including its persistent cadence.
        if len(config.targets) > 4 or len(config.interfaces) > 2:
            raise ValueError("API admite até 4 destinos e 2 interfaces")
        if config.timeout_seconds > 2 or config.interval_seconds > 5:
            raise ValueError("API requer timeout <=2 e interval_seconds=5")
        if sum(len(t.services) for t in config.targets) > 4 or config.max_samples > 100:
            raise ValueError("API admite até 4 serviços e 100 amostras")
        for target in config.targets:
            self.settings.authorize(target.host)
            for service in target.services:
                self.settings.authorize(target.host, service.port)
        return config

    def monitor(self) -> Result:
        with self.operation():
            raw = self.store.get("settings", "monitor_config")
            if raw is None:
                raise HTTPException(409, "configure monitoramento primeiro")
            config = self.config(raw)
            with tempfile.TemporaryDirectory(dir=self.settings.state_dir) as directory:
                path = Path(directory) / "monitor.json"
                state = self.store.get("settings", "monitor_state")
                if state is not None:
                    save_state(path, state)
                try:
                    result = monitoring.run_monitor(
                        config, authorized=True, path=path, cycles=1
                    )
                except Exception:
                    # Preserve the engine's reserved cadence even if collection
                    # fails after sending probes, without committing projections.
                    reserved = load_state(path)
                    if reserved is not None:
                        with self.store.transaction() as db:
                            self.store.put(db, "settings", reserved, "monitor_state")
                    raise
                state = load_state(path)
            with self.store.transaction() as db:
                self.store.put(db, "settings", state, "monitor_state")
                self.store.put(db, "settings", result, "monitor_report")
                self.store.put(db, "diagnostics", {"kind": "monitor", "result": result})
                # Engine already performs retention/deduplication. These tables
                # are replaceable projections of its canonical state.
                for table, key in (
                    ("metrics", "history"),
                    ("events", "events"),
                    ("alerts", "alerts"),
                    ("devices", "devices"),
                ):
                    if table == "devices":
                        db.execute("DELETE FROM devices WHERE key LIKE 'monitor:%'")
                    else:
                        db.execute(f"DELETE FROM {table}")
                    for index, item in enumerate(result[key]):
                        self.store.put(db, table, item, f"monitor:{index}")
            return Result(data=result)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the local API; startup rejects root and concurrent server instances."""
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if os.geteuid() == 0:
            raise RuntimeError("a API não pode executar como root")
        store = Store(settings.state_dir, settings.retention_rows)
        with locked(settings.state_dir / "server"):
            app.state.backend = Backend(settings, store)
            # Optional assistant: its failures are reported, never fatal.
            client = (
                OllamaClient(
                    url=settings.atlas_ollama_url,
                    model=settings.atlas_model,
                    num_ctx=settings.atlas_num_ctx,
                    max_tokens=settings.atlas_max_tokens,
                    timeout=settings.atlas_timeout,
                    keep_alive=settings.atlas_keep_alive,
                    num_thread=settings.atlas_num_thread,
                )
                if settings.atlas_enabled and settings.atlas_ai_enabled
                else None
            )
            app.state.atlas = AtlasService(
                settings.knowledge_path,
                enabled=settings.atlas_enabled,
                client=client,
                semantic=SemanticSearch(
                    settings.knowledge_path, memory=available_memory_mb
                )
                if settings.atlas_semantic_enabled
                else None,
            )
            yield

    app = FastAPI(
        title="NetAtlas",
        version="0.1.0",
        lifespan=lifespan,
        redoc_url=None,
        responses={
            code: {"model": Error}
            for code in (400, 401, 403, 408, 409, 413, 422, 429, 500, 502, 503, 504)
        },
    )
    bearer = HTTPBearer(auto_error=False)

    def authenticated(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> None:
        # Actual constant-time authentication runs in RequestBoundary, before parsing.
        if credentials is None:
            raise HTTPException(401, "autenticação necessária")

    def backend() -> Backend:
        return app.state.backend

    @app.exception_handler(Exception)
    async def internal_error(request: Any, exc: Exception) -> JSONResponse:
        LOG.error("request_failed category=%s", type(exc).__name__)
        return JSONResponse({"error": "falha interna"}, status_code=500)

    async def known_error(request: Any, exc: Exception) -> JSONResponse:
        if isinstance(exc, StarletteHTTPException):
            code, message = exc.status_code, str(exc.detail)
        elif isinstance(exc, PermissionError):
            code, message = 403, "operação fora do escopo autorizado"
        elif isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)) or isinstance(
            exc.__cause__, (TimeoutError, subprocess.TimeoutExpired)
        ):
            code, message = 504, "tempo de operação esgotado"
        elif isinstance(exc, sqlite3.Error):
            code, message = 503, "persistência temporariamente indisponível"
        elif isinstance(exc, OSError):
            code, message = 502, "falha de operação local ou rede"
        elif isinstance(exc, DiagnosticsError):
            code, message = 400, "motor rejeitou a operação ou recurso indisponível"
        else:
            code, message = 422, "entrada inválida"
        # Never log paths, IPs, request bodies, tokens or engine exception text.
        LOG.info("request_rejected status=%d category=%s", code, type(exc).__name__)
        return JSONResponse({"error": message}, status_code=code)

    for error in (
        StarletteHTTPException,
        RequestValidationError,
        PermissionError,
        TimeoutError,
        subprocess.TimeoutExpired,
        sqlite3.Error,
        OSError,
        DiagnosticsError,
        ValueError,
    ):
        app.add_exception_handler(error, known_error)

    from fastapi import APIRouter

    router = APIRouter(prefix="/api/v1", dependencies=[Depends(authenticated)])

    @router.get("/overview", response_model=Result)
    def overview() -> Result:
        b = backend()
        with b.operation():
            return Result(
                data={
                    "interfaces": list_interfaces(),
                    "gateways": default_gateway(),
                    "devices": b.store.page("devices", 1, 0)["total"],
                    "alerts": b.store.page("alerts", 1, 0)["total"],
                }
            )

    @router.get("/interfaces", response_model=Result)
    def interfaces() -> Result:
        with backend().operation():
            return Result(data=list_interfaces())

    @router.post("/devices/refresh", response_model=Result)
    def refresh_devices() -> Result:
        b = backend()
        with b.operation():
            with tempfile.TemporaryDirectory(dir=settings.state_dir) as directory:
                path = Path(directory) / "inventory.json"
                state = b.store.get("settings", "inventory_state")
                if state is not None:
                    save_inventory(path, state)
                result = discovery.devices(state_path=path)
                state = read_json(path, 16 * 1024 * 1024, private=True)
            with b.store.transaction() as db:
                b.store.put(db, "settings", state, "inventory_state")
                db.execute("DELETE FROM devices WHERE key LIKE 'inventory:%'")
                for index, device in enumerate(result["devices"]):
                    b.store.put(db, "devices", device, f"inventory:{index}")
            return Result(data=result)

    @router.post("/diagnostics/connectivity", response_model=Result)
    def connectivity(body: Destination) -> Result:
        host = settings.authorize(body.host)
        return backend().execute(
            "connectivity",
            lambda: diagnostics.ping(
                host, count=1, interval=0.2, timeout=max(1, int(body.timeout))
            ),
        )

    @router.post("/diagnostics/protocols", response_model=Result)
    def protocol(body: ProtocolRequest) -> Result:
        host = settings.authorize(body.host, body.port)
        options = {"authorized": True, "timeout": body.timeout}

        def call() -> Any:
            if body.protocol == "tcp":
                return protocols.tcp_check(host, body.port, **options)
            if body.protocol == "tls":
                return protocols.tls_check(host, port=body.port, **options)
            if body.protocol == "udp_dns":
                return protocols.udp_check(
                    host, body.port, domain=validate_host(body.domain), **options
                )
            if body.protocol == "dns":
                return dns_check(
                    validate_host(body.domain),
                    server=host,
                    port=body.port,
                    record_types=body.record_types,
                    **options,
                )
            literal = f"[{host}]" if ":" in host else host
            return protocols.http_check(
                f"{body.protocol}://{literal}:{body.port}/", **options
            )

        return backend().execute("protocol", call)

    @router.post("/addressing/subnet", response_model=Result)
    def subnet(body: SubnetRequest) -> Result:
        return backend().execute("subnet", lambda: addressing.subnet(body.network))

    @router.post("/addressing/address", response_model=Result)
    def address(body: AddressRequest) -> Result:
        return backend().execute("address", lambda: addressing.classify(body.address))

    @router.post("/addressing/cidr", response_model=Result)
    def cidr(body: CIDRRequest) -> Result:
        return backend().execute(
            "cidr",
            lambda: addressing.cidr(
                body.networks,
                new_prefix=body.new_prefix,
                supernet_prefix=body.supernet_prefix,
            ),
        )

    @router.post("/addressing/vlsm", response_model=Result)
    def vlsm(body: VLSMRequest) -> Result:
        return backend().execute(
            "vlsm",
            lambda: addressing.vlsm(
                body.network,
                [int(value) for value in body.requirements],
                point_to_point=body.point_to_point,
            ),
        )

    @router.post("/routing/trace", response_model=Result)
    def trace(body: TraceRequest) -> Result:
        host = settings.authorize(body.host)
        # The M03 engine uses traditional UDP traceroute with one probe per hop.
        # Include both the base and the final increment conservatively; checking
        # only the IP would bypass the server's destination-port policy.
        for port in range(33434, 33434 + body.max_hops + 1):
            settings.authorize(host, port)
        return backend().execute(
            "trace",
            lambda: routing.trace(
                host, authorized=True, max_hops=body.max_hops, timeout=body.timeout
            ),
        )

    @router.post("/packets/analyze", response_model=Result)
    def analyze(body: PacketRequest) -> Result:
        def call() -> Any:
            try:
                raw = base64.b64decode(body.pcap_base64, validate=True)
            except (binascii.Error, ValueError):
                raise ValueError("base64 inválido") from None
            with tempfile.TemporaryDirectory(dir=settings.state_dir) as directory:
                path = Path(directory) / "input.pcap"
                path.write_bytes(raw)
                return packets.analyze(
                    path,
                    count=body.count,
                    protocol=body.protocol,
                    host=body.host,
                    port=body.port,
                )

        return backend().execute("packets", call)

    @router.put("/settings/monitor", response_model=Result)
    def configure(body: MonitorRequest) -> Result:
        b = backend()
        with b.operation():
            config = json.loads(json.dumps(asdict(b.config(body.config.model_dump()))))
            current = b.store.get("settings", "monitor_config")
            if current and current != config:
                raise HTTPException(
                    409, "configuração possui histórico; use outro diretório de estado"
                )
            with b.store.transaction() as db:
                b.store.put(db, "settings", config, "monitor_config")
        return Result(data=config)

    @router.get("/settings/monitor", response_model=Result)
    def configuration() -> Result:
        return Result(data=backend().store.get("settings", "monitor_config"))

    @router.get("/settings/server", response_model=Result)
    def server_configuration() -> Result:
        # Credentials and filesystem paths never cross the HTTP boundary.
        return Result(
            data={
                "allowed_networks": settings.allowed_networks,
                "allowed_ports": settings.allowed_ports,
                "allow_remote": settings.allow_remote,
                "requests_per_minute": settings.requests_per_minute,
                "max_body_bytes": settings.max_body_bytes,
                "retention_rows": settings.retention_rows,
                "capture_available": False,
                "monitor_limits": {
                    "targets": 4,
                    "services": 4,
                    "interfaces": 2,
                    "interval_seconds": 5,
                    "timeout_seconds": 2,
                    "max_samples": 100,
                    "retention_days": 90,
                },
            }
        )

    @router.post("/monitoring/run", response_model=Result)
    def run_monitor() -> Result:
        return backend().monitor()

    @router.get("/monitoring", response_model=Result)
    def monitor_report() -> Result:
        return Result(data=backend().store.get("settings", "monitor_report"))

    @router.get("/security/audit", response_model=Result)
    def audit() -> Result:
        report = backend().store.get("settings", "monitor_report")
        return Result(
            data={
                key: report[key]
                for key in ("alerts", "possible_problems", "limitations")
            }
            if report
            else None
        )

    @router.post("/security/tls", response_model=Result)
    def tls_audit(
        body: Destination, port: Annotated[int, Query(ge=1, le=65535)] = 443
    ) -> Result:
        host = settings.authorize(body.host, port)
        return backend().execute(
            "tls_audit",
            lambda: protocols.tls_check(
                host, port=port, authorized=True, timeout=body.timeout
            ),
        )

    def add_page(path: str, table: str) -> None:
        def page(limit: Limit = 50, offset: Offset = 0) -> Page:
            return Page.model_validate(backend().store.page(table, limit, offset))

        router.add_api_route(
            path, page, methods=["GET"], response_model=Page, name=table
        )

    for path, table in (
        ("/devices", "devices"),
        ("/diagnostics/history", "diagnostics"),
        ("/metrics", "metrics"),
        ("/events", "events"),
        ("/alerts", "alerts"),
    ):
        add_page(path, table)
    router.include_router(build_atlas_router(lambda: app.state.atlas))
    app.include_router(router)
    if (WEB_DIST / "index.html").is_file():
        app.mount("/ui", StaticFiles(directory=WEB_DIST, html=True), name="dashboard")
    if settings.cors_origins:
        app.add_middleware(
            APIAccessCORS,
            allow_origins=settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT"],
            allow_headers=["Authorization", "Content-Type"],
        )
    # Last added is outermost: preflights must obey admission and remote policy.
    app.add_middleware(RequestBoundary, settings=settings)
    return app


def main() -> None:
    """Run one worker with local bind, no proxy trust and no access log."""
    import uvicorn

    try:
        settings = Settings.from_env()
    except ValueError:
        raise SystemExit(
            "configuração NETATLAS inválida; consulte docs/backend-api.md"
        ) from None
    uvicorn.run(
        create_app(settings),
        host=settings.host,
        port=settings.port,
        workers=1,
        proxy_headers=False,
        access_log=False,
        limit_concurrency=16,
        timeout_keep_alive=5,
        timeout_graceful_shutdown=120,
        server_header=False,
    )
