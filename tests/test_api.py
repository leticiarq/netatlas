"""In-process ASGI endpoint tests with synthetic data and no network sockets."""

import base64
import copy
import socket
import sqlite3
import struct
import subprocess
from datetime import UTC, datetime, timedelta
from threading import Event, Thread

import pytest
from fastapi.testclient import TestClient as ASGITestClient
from pydantic import ValidationError

from netatlas import api, discovery, monitoring
from netatlas.api_settings import Settings
from netatlas.interfaces import DiagnosticsError

SOCKET = socket.socket
AUTH = {"Authorization": "Bearer " + "synthetic-test-value-" * 3}
HOST = "192.0.2.1"
CONFIG = {
    "targets": [{"host": HOST}],
    "interval_seconds": 5,
    "max_samples": 10,
    "thresholds": {"consecutive": 1},
}


def TestClient(*args, **kwargs):
    kwargs.setdefault("client", ("127.0.0.1", 50000))
    return ASGITestClient(*args, **kwargs)


@pytest.fixture
def api_environment(monkeypatch, tmp_path):
    def unix_only(family=socket.AF_INET, *args, **kwargs):
        # asyncio/TestClient need an AF_UNIX socketpair for their wakeup pipe.
        # INET sockets and all real resolution remain forbidden.
        if family != socket.AF_UNIX:
            pytest.fail("API test attempted network access")
        return SOCKET(family, *args, **kwargs)

    monkeypatch.setattr(socket, "socket", unix_only)
    monkeypatch.setattr(api.os, "geteuid", lambda: 1000)
    return Settings(
        state_dir=tmp_path / "private",
        token=AUTH["Authorization"][7:],
        allowed_networks=["192.0.2.0/24", "2001:db8::/32"],
        allowed_ports=[53, 80, 443, *range(33434, 33451)],
    )


@pytest.fixture
def client(api_environment):
    with TestClient(api.create_app(api_environment), headers=AUTH) as client:
        yield client


def test_auth_docs_and_empty_pages(client):
    assert (
        client.get("/api/v1/interfaces", headers={"Authorization": "wrong"}).status_code
        == 401
    )
    assert client.get("/docs", headers={"Authorization": ""}).status_code == 200
    spec = client.get("/openapi.json").json()
    assert spec["components"]["securitySchemes"]["HTTPBearer"]
    for path in ("devices", "diagnostics/history", "metrics", "alerts", "events"):
        response = client.get(f"/api/v1/{path}?limit=2&offset=0")
        assert response.status_code == 200
        assert response.json() == {"total": 0, "items": [], "limit": 2, "offset": 0}
    for path in ("monitoring", "security/audit", "settings/monitor"):
        assert client.get(f"/api/v1/{path}").json()["data"] is None
    assert client.post("/api/v1/monitoring/run").status_code == 409


def test_interfaces_overview(client, monkeypatch):
    monkeypatch.setattr(api, "list_interfaces", lambda: [{"name": "lab0"}])
    monkeypatch.setattr(api, "default_gateway", lambda: [])
    assert client.get("/api/v1/interfaces").json()["data"] == [{"name": "lab0"}]
    assert client.get("/api/v1/overview").json()["data"]["devices"] == 0


@pytest.mark.parametrize(
    "host",
    [
        "example.test",
        "http://192.0.2.1/",
        "192.0.2.1;id",
        "-c",
        "127.0.0.1",
        "169.254.169.254",
        "224.0.0.1",
        "0.0.0.0",
        "::ffff:192.0.2.1",
        "fe80::1%lab0",
        "198.51.100.1",
        "192.0.2.1\n",
    ],
)
def test_scope_precedes_engine(client, monkeypatch, host):
    monkeypatch.setattr(api.diagnostics, "ping", lambda *a, **k: pytest.fail("probe"))
    assert (
        client.post("/api/v1/diagnostics/connectivity", json={"host": host}).status_code
        == 403
    )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"host": HOST, "shell": "id"},
        {"host": HOST, "timeout": True},
        {"host": HOST, "timeout": 100},
        {"host": 123},
        {"host": HOST, "timeout": "1"},
    ],
)
def test_input_validation(client, body):
    response = client.post("/api/v1/diagnostics/connectivity", json=body)
    assert response.status_code == 422
    assert response.json() == {"error": "entrada inválida"}


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "limit=x"])
def test_invalid_pagination(client, query):
    assert client.get("/api/v1/devices?" + query).status_code == 422


def test_connectivity_persisted_and_history_paginated(client, monkeypatch):
    calls = []

    def ping(host, **kwargs):
        calls.append((host, kwargs))
        return {"received": 0, "sent": 1}

    monkeypatch.setattr(api.diagnostics, "ping", ping)
    response = client.post("/api/v1/diagnostics/connectivity", json={"host": HOST})
    assert response.status_code == 200
    assert calls == [(HOST, {"count": 1, "interval": 0.2, "timeout": 2})]
    assert (
        client.post(
            "/api/v1/addressing/subnet", json={"network": "192.0.2.130/25"}
        ).status_code
        == 200
    )
    page = client.get("/api/v1/diagnostics/history?limit=1&offset=1").json()
    assert page["total"] == 2
    assert page["items"][0]["data"]["kind"] == "connectivity"
    assert (
        client.post(
            "/api/v1/addressing/subnet", json={"network": "invalid"}
        ).status_code
        == 400
    )


@pytest.mark.parametrize(
    "exception,status",
    [
        (TimeoutError("private-value"), 504),
        (OSError("private-value"), 502),
        (DiagnosticsError("private-value"), 400),
        (sqlite3.OperationalError("private-value"), 503),
    ],
)
def test_failure_sanitization(client, monkeypatch, caplog, exception, status):
    def fail(*args, **kwargs):
        raise exception

    monkeypatch.setattr(api.diagnostics, "ping", fail)
    response = client.post("/api/v1/diagnostics/connectivity", json={"host": HOST})
    assert response.status_code == status
    assert "private-value" not in response.text + caplog.text
    assert client.get("/api/v1/diagnostics/history").json()["total"] == 0


@pytest.mark.parametrize("protocol", ["tcp", "tls", "udp_dns", "dns", "http", "https"])
def test_protocol_dispatch(client, monkeypatch, protocol):
    calls = []

    def check(*args, **kwargs):
        calls.append((args, kwargs))
        return {"status": "timeout"}

    for name in ("tcp_check", "tls_check", "udp_check", "http_check"):
        monkeypatch.setattr(api.protocols, name, check)
    monkeypatch.setattr(api, "dns_check", check)
    response = client.post(
        "/api/v1/diagnostics/protocols",
        json={"protocol": protocol, "host": HOST, "port": 53},
    )
    assert response.status_code == 200
    assert calls[0][1]["authorized"] is True
    assert calls[0][1]["timeout"] == 2
    if protocol == "dns":
        assert calls[0][1]["server"] == HOST
    response = client.post(
        "/api/v1/diagnostics/protocols",
        json={"protocol": protocol, "host": HOST, "port": 22},
    )
    assert response.status_code == 403
    assert len(calls) == 1


def test_dns_record_type_selection(client, monkeypatch):
    calls = []

    def check(*args, **kwargs):
        calls.append(kwargs)
        return {"status": "ok"}

    monkeypatch.setattr(api, "dns_check", check)
    body = {"protocol": "dns", "host": HOST, "port": 53, "domain": "example.test"}
    assert client.post("/api/v1/diagnostics/protocols", json=body).status_code == 200
    assert calls[-1]["record_types"] is None
    body["record_types"] = ["AAAA", "MX"]
    assert client.post("/api/v1/diagnostics/protocols", json=body).status_code == 200
    assert calls[-1]["record_types"] == ["AAAA", "MX"]
    for invalid in (["SOA"], [], ["A", "A"], ["A", "AAAA", "CNAME", "MX", "TXT", "A"]):
        body["record_types"] = invalid
        response = client.post("/api/v1/diagnostics/protocols", json=body)
        assert response.status_code == 422, invalid
    body.update(protocol="tcp", record_types=["A"])
    response = client.post("/api/v1/diagnostics/protocols", json=body)
    assert response.status_code == 422
    assert len(calls) == 2


def test_trace_tls_and_packets(client, monkeypatch):
    monkeypatch.setattr(
        api.routing, "trace", lambda *a, **k: {"hops": [], "budget": k["max_hops"]}
    )
    monkeypatch.setattr(
        api.protocols, "tls_check", lambda *a, **k: {"status": "verified"}
    )
    assert (
        client.post("/api/v1/routing/trace", json={"host": HOST}).json()["data"][
            "budget"
        ]
        == 8
    )
    assert (
        client.post(
            "/api/v1/routing/trace", json={"host": HOST, "max_hops": 33}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/v1/security/tls", json={"host": HOST}).json()["data"][
            "status"
        ]
        == "verified"
    )
    pcap = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    response = client.post(
        "/api/v1/packets/analyze", json={"pcap_base64": base64.b64encode(pcap).decode()}
    )
    assert response.status_code == 200
    assert response.json()["data"]["examined"] == 0
    assert (
        client.post(
            "/api/v1/packets/analyze", json={"pcap_base64": "!invalid"}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/v1/packets/analyze", json={"path": "/etc/passwd"}).status_code
        == 422
    )
    assert (
        client.post("/api/v1/packets/analyze", json={"pcap_base64": "YWJj"}).status_code
        == 400
    )


def test_device_refresh_restores_inventory(client, monkeypatch):
    monkeypatch.setattr(
        discovery,
        "neighbors",
        lambda interface: [
            {
                "ip": HOST,
                "mac": "02:00:00:00:00:01",
                "interface": "lab0",
                "state": "REACHABLE",
            }
        ],
    )
    for _ in range(2):
        response = client.post("/api/v1/devices/refresh")
        assert response.status_code == 200, response.text
    devices = client.get("/api/v1/devices").json()
    assert devices["total"] == 1
    assert response.json()["data"]["new_devices"] == []


def synthetic_sample(config, stop):
    return {
        "at": monitoring._now().isoformat(),
        "targets": [
            {
                "host": HOST,
                "icmp": {
                    "status": "no_reply",
                    "sent": 3,
                    "received": 0,
                    "packet_loss_percent": 100,
                    "rtt_avg_ms": None,
                    "rtt_min_ms": None,
                    "rtt_max_ms": None,
                },
                "services": [],
            }
        ],
        "interfaces": [],
        "neighbors": [],
        "wireless": [],
        "limitations": [],
    }


def test_monitor_atomic_projections_and_restart(api_environment, monkeypatch):
    monkeypatch.setattr(monitoring, "_collect", synthetic_sample)
    now = [datetime(2026, 12, 23, tzinfo=UTC)]
    monkeypatch.setattr(monitoring, "_now", lambda: now[0])
    for cycle in range(2):
        with TestClient(api.create_app(api_environment), headers=AUTH) as client:
            assert (
                client.put(
                    "/api/v1/settings/monitor", json={"config": CONFIG}
                ).status_code
                == 200
            )
            response = client.post("/api/v1/monitoring/run")
            assert response.status_code == 200, response.text
            assert response.json()["data"]["samples_retained"] == cycle + 1
            assert client.get("/api/v1/metrics").json()["total"] == cycle + 1
            assert client.get("/api/v1/alerts").json()["total"] >= 1
            assert client.get("/api/v1/events").json()["total"] >= 1
            assert client.get("/api/v1/security/audit").json()["data"][
                "possible_problems"
            ]
            changed = copy.deepcopy(CONFIG)
            changed["thresholds"]["consecutive"] = 2
            assert (
                client.put(
                    "/api/v1/settings/monitor", json={"config": changed}
                ).status_code
                == 409
            )
        now[0] += timedelta(seconds=6)


@pytest.mark.parametrize(
    "config",
    [
        {**CONFIG, "targets": [{"host": "example.test"}]},
        {
            **CONFIG,
            "targets": [{"host": HOST, "services": [{"protocol": "tcp", "port": 22}]}],
        },
        {**CONFIG, "max_samples": 1000},
        {**CONFIG, "interval_seconds": 60},
        {**CONFIG, "timeout_seconds": 10},
        {**CONFIG, "unknown": True},
    ],
)
def test_monitor_config_safety(client, config):
    assert client.put(
        "/api/v1/settings/monitor", json={"config": config}
    ).status_code in {400, 403, 422}


def test_operation_concurrency(client, monkeypatch):
    entered, finish = Event(), Event()

    def ping(*args, **kwargs):
        entered.set()
        assert finish.wait(5)
        return {}

    monkeypatch.setattr(api.diagnostics, "ping", ping)
    responses = []
    thread = Thread(
        target=lambda: responses.append(
            client.post("/api/v1/diagnostics/connectivity", json={"host": HOST})
        )
    )
    thread.start()
    assert entered.wait(5)
    try:
        assert (
            client.post(
                "/api/v1/diagnostics/connectivity", json={"host": HOST}
            ).status_code
            == 409
        )
        assert client.get("/api/v1/diagnostics/history").status_code == 200
    finally:
        finish.set()
        thread.join(5)
    assert responses[0].status_code == 200


def test_rate_and_body_limits(api_environment):
    limited = api_environment.model_copy(
        update={"requests_per_minute": 2, "max_body_bytes": 1024}
    )
    with TestClient(api.create_app(limited), headers=AUTH) as client:
        assert (
            client.post("/api/v1/addressing/subnet", content=b"x" * 1025).status_code
            == 413
        )
        assert client.get("/api/v1/devices").status_code == 200
        assert client.get("/api/v1/devices").status_code == 429


def test_root_and_multiple_workers_rejected(api_environment, monkeypatch):
    monkeypatch.setattr(api.os, "geteuid", lambda: 0)
    with (
        pytest.raises(RuntimeError, match="root"),
        TestClient(api.create_app(api_environment)),
    ):
        pass
    monkeypatch.setattr(api.os, "geteuid", lambda: 1000)
    with TestClient(api.create_app(api_environment)):
        with (
            pytest.raises(DiagnosticsError, match="execução"),
            TestClient(api.create_app(api_environment)),
        ):
            pass


def test_remote_and_cors(api_environment):
    with pytest.raises(ValidationError):
        Settings(token=AUTH["Authorization"][7:], host="0.0.0.0")
    with pytest.raises(ValidationError):
        Settings(token="short")
    with pytest.raises(ValidationError):
        Settings(token=AUTH["Authorization"][7:], cors_origins=["*"])
    enabled = api_environment.model_copy(
        update={"cors_origins": ["http://localhost:3000"]}
    )
    with TestClient(api.create_app(enabled), headers=AUTH) as client:
        response = client.options(
            "/api/v1/devices",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert (
            response.headers["access-control-allow-origin"] == "http://localhost:3000"
        )
        response = client.get(
            "/api/v1/devices", headers={"Origin": "https://example.test"}
        )
        assert "access-control-allow-origin" not in response.headers
    with TestClient(
        api.create_app(api_environment), client=("198.51.100.1", 10000), headers=AUTH
    ) as client:
        assert client.get("/api/v1/devices").status_code == 403


def test_environment(monkeypatch, tmp_path):
    for key, value in {
        "TOKEN": AUTH["Authorization"][7:],
        "STATE_DIR": str(tmp_path),
        "ALLOWED_NETWORKS": "192.0.2.0/24",
        "ALLOWED_PORTS": "53,443",
        "PORT": "8080",
    }.items():
        monkeypatch.setenv("NETATLAS_" + key, value)
    settings = Settings.from_env()
    assert settings.allowed_ports == [53, 443]
    assert settings.port == 8080
    assert settings.authorize(HOST, 443) == HOST


def test_unexpected_failure_never_escapes_to_server_log(client, monkeypatch, caplog):
    def fail(*args, **kwargs):
        raise RuntimeError("sensitive-engine-detail")

    monkeypatch.setattr(api.diagnostics, "ping", fail)
    response = client.post("/api/v1/diagnostics/connectivity", json={"host": HOST})
    assert response.status_code == 500
    assert "sensitive-engine-detail" not in response.text + caplog.text


def test_monitor_failure_preserves_cadence(client, monkeypatch):
    def fail(config, stop):
        raise TimeoutError("private-target")

    monkeypatch.setattr(monitoring, "_collect", fail)
    assert (
        client.put("/api/v1/settings/monitor", json={"config": CONFIG}).status_code
        == 200
    )
    assert client.post("/api/v1/monitoring/run").status_code == 504
    backend = client.app.state.backend
    state = backend.store.get("settings", "monitor_state")
    assert state["next_run_at"]
    assert state["samples"] == []
    assert backend.store.page("metrics", 10, 0)["total"] == 0
    assert backend.store.get("settings", "monitor_report") is None


def test_monitor_write_failure_keeps_previous_snapshot(client, monkeypatch):
    monkeypatch.setattr(monitoring, "_collect", synthetic_sample)
    assert (
        client.put("/api/v1/settings/monitor", json={"config": CONFIG}).status_code
        == 200
    )
    store = client.app.state.backend.store
    original = store.put

    def fail(db, table, data, key=None):
        if table == "alerts":
            raise sqlite3.OperationalError("synthetic full disk")
        return original(db, table, data, key)

    monkeypatch.setattr(store, "put", fail)
    assert client.post("/api/v1/monitoring/run").status_code == 503
    assert store.get("settings", "monitor_state") is None
    assert store.get("settings", "monitor_report") is None
    assert store.page("metrics", 10, 0)["total"] == 0


def test_body_deadline_chunk_limit_and_capacity(api_environment, monkeypatch):
    import asyncio

    async def exercise():
        calls = []
        responses = []

        async def app(scope, receive, send):
            calls.append(True)

        boundary = api.RequestBoundary(app, api_environment)
        scope = {
            "type": "http",
            "path": "/api/v1/devices",
            "headers": [
                (b"authorization", AUTH["Authorization"].encode()),
            ],
            "client": ("127.0.0.1", 1234),
        }

        async def send(message):
            responses.append(message)

        async def timeout_receive():
            raise TimeoutError

        await boundary(scope, timeout_receive, send)
        assert responses[0]["status"] == 408
        assert boundary.active == 0
        assert not calls
        responses.clear()
        boundary.active = 8
        await boundary(scope, timeout_receive, send)
        assert responses[0]["status"] == 503
        assert not calls
        boundary.active = 0
        responses.clear()
        chunks = iter(
            [
                {"type": "http.request", "body": b"x" * 1_000_001, "more_body": True},
                {"type": "http.request", "body": b"x" * 1_000_001},
            ]
        )

        async def receive():
            return next(chunks)

        await boundary(scope, receive, send)
        assert responses[0]["status"] == 413
        assert not calls
        assert boundary.active == 0

    asyncio.run(exercise())


def test_env_error_does_not_print_token(monkeypatch, capsys):
    monkeypatch.setenv("NETATLAS_TOKEN", "private-not-to-print")
    with pytest.raises(SystemExit) as exc:
        api.main()
    assert "private-not-to-print" not in str(exc.value) + capsys.readouterr().err


@pytest.mark.parametrize("host", [HOST, "2001:db8::1"])
def test_trace_requires_entire_udp_port_range(api_environment, monkeypatch, host):
    calls = []
    monkeypatch.setattr(api.routing, "trace", lambda *a, **k: calls.append(k) or {})
    # Missing the last port must fail even when all service ports are allowed.
    restricted = api_environment.model_copy(
        update={"allowed_ports": [53, 80, 443, *range(33434, 33442)]}
    )
    with TestClient(api.create_app(restricted), headers=AUTH) as client:
        response = client.post("/api/v1/routing/trace", json={"host": host})
        assert response.status_code == 403
        assert not calls
        assert client.get("/api/v1/diagnostics/history").json()["total"] == 0
        response = client.post(
            "/api/v1/routing/trace", json={"host": host, "max_hops": 7}
        )
        assert response.status_code == 200
        assert calls == [{"authorized": True, "max_hops": 7, "timeout": 1}]


def test_trace_timeout_limit_in_openapi(client, monkeypatch):
    monkeypatch.setattr(api.routing, "trace", lambda *a, **k: pytest.fail("probe"))
    assert (
        client.post(
            "/api/v1/routing/trace", json={"host": HOST, "timeout": 4}
        ).status_code
        == 422
    )
    schema = client.get("/openapi.json").json()["components"]["schemas"]
    assert schema["TraceRequest"]["properties"]["timeout"]["maximum"] == 3


@pytest.mark.parametrize("operation", ["connectivity", "trace"])
def test_engine_subprocess_timeout_is_504(client, monkeypatch, caplog, operation):
    from netatlas import interfaces

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(["private-target"], 1, stderr="private-error")

    monkeypatch.setattr(interfaces.subprocess, "run", timeout)
    path = (
        "diagnostics/connectivity" if operation == "connectivity" else "routing/trace"
    )
    response = client.post("/api/v1/" + path, json={"host": HOST})
    assert response.status_code == 504
    assert response.json() == {"error": "tempo de operação esgotado"}
    assert "private-target" not in response.text + caplog.text
    assert "private-error" not in response.text + caplog.text
    assert client.get("/api/v1/diagnostics/history").json()["total"] == 0


def test_cors_preflights_obey_rate_limit_without_bearer(api_environment):
    settings = api_environment.model_copy(
        update={"cors_origins": ["http://localhost:3000"], "requests_per_minute": 1}
    )
    headers = {
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "GET",
    }
    with TestClient(api.create_app(settings)) as client:
        assert client.options("/api/v1/devices", headers=headers).status_code == 200
        response = client.options("/api/v1/devices", headers=headers)
        assert response.status_code == 429
        assert response.json() == {"error": "limite de requisições atingido"}
        assert response.headers["access-control-allow-origin"] == headers["Origin"]


def test_cors_preflight_cannot_bypass_remote_policy(api_environment):
    settings = api_environment.model_copy(
        update={"cors_origins": ["http://localhost:3000"]}
    )
    with TestClient(api.create_app(settings), client=("198.51.100.1", 10000)) as client:
        response = client.options(
            "/api/v1/devices",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 403
        assert response.json() == {"error": "acesso remoto desabilitado"}


@pytest.mark.parametrize(
    "origin,method,requested_headers",
    [
        ("https://example.test", "GET", "Authorization"),
        ("http://localhost:3000", "DELETE", "Authorization"),
        ("http://localhost:3000", "GET", "X-Arbitrary"),
    ],
)
def test_cors_errors_use_json_envelope(
    api_environment, origin, method, requested_headers
):
    settings = api_environment.model_copy(
        update={"cors_origins": ["http://localhost:3000"]}
    )
    with TestClient(api.create_app(settings)) as client:
        response = client.options(
            "/api/v1/devices",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": requested_headers,
            },
        )
        assert response.status_code == 400
        assert response.json() == {"error": "preflight CORS não autorizado"}
        if origin != "http://localhost:3000":
            assert "access-control-allow-origin" not in response.headers
        else:
            assert response.headers["access-control-allow-origin"] == origin


def test_boundary_errors_readable_only_from_allowed_origin(api_environment):
    settings = api_environment.model_copy(
        update={"cors_origins": ["http://localhost:3000"]}
    )
    with TestClient(api.create_app(settings)) as client:
        for origin in ("http://localhost:3000", "https://example.test"):
            response = client.get("/api/v1/devices", headers={"Origin": origin})
            assert response.status_code == 401
            assert ("access-control-allow-origin" in response.headers) == (
                origin == "http://localhost:3000"
            )


def test_sqlite_lock_returns_sanitized_503_and_recovers(client):
    store = client.app.state.backend.store
    with store.transaction() as db:
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 2000
        db.execute("BEGIN EXCLUSIVE")
        response = client.get("/api/v1/devices")
        assert response.status_code == 503
        assert response.json() == {"error": "persistência temporariamente indisponível"}
    assert client.get("/api/v1/devices").status_code == 200


def test_monitor_rechecks_scope_after_restart(api_environment, monkeypatch):
    monkeypatch.setattr(monitoring, "run_monitor", lambda *a, **k: pytest.fail("probe"))
    with TestClient(api.create_app(api_environment), headers=AUTH) as client:
        assert (
            client.put("/api/v1/settings/monitor", json={"config": CONFIG}).status_code
            == 200
        )
    restricted = api_environment.model_copy(update={"allowed_networks": []})
    with TestClient(api.create_app(restricted), headers=AUTH) as client:
        assert client.post("/api/v1/monitoring/run").status_code == 403


def test_runner_uses_safe_uvicorn_options(api_environment, monkeypatch):
    import uvicorn

    calls = []
    monkeypatch.setattr(api.Settings, "from_env", lambda: api_environment)
    monkeypatch.setattr(uvicorn, "run", lambda app, **kwargs: calls.append(kwargs))
    api.main()
    assert len(calls) == 1
    assert calls[0]["host"] == "127.0.0.1"
    assert calls[0]["workers"] == 1
    assert calls[0]["proxy_headers"] is False
    assert calls[0]["access_log"] is False
    assert calls[0]["limit_concurrency"] == 16


def test_unauthenticated_body_never_read(api_environment):
    import asyncio

    async def exercise():
        async def forbidden(*args):
            pytest.fail("unauthenticated request reached body or engine")

        responses = []

        async def send(message):
            responses.append(message)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/diagnostics/connectivity",
            "headers": [],
            "client": ("127.0.0.1", 1234),
        }
        await api.RequestBoundary(forbidden, api_environment)(scope, forbidden, send)
        assert responses[0]["status"] == 401

    asyncio.run(exercise())


def test_forwarded_headers_cannot_bypass_remote_policy(api_environment):
    with TestClient(
        api.create_app(api_environment), client=("198.51.100.1", 10000), headers=AUTH
    ) as client:
        response = client.get(
            "/api/v1/devices", headers={"X-Forwarded-For": "127.0.0.1"}
        )
        assert response.status_code == 403


def test_dashboard_server_policy_is_read_only_and_never_exposes_secrets(client):
    response = client.get("/api/v1/settings/server")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["allowed_networks"] == ["192.0.2.0/24", "2001:db8::/32"]
    assert data["capture_available"] is False
    assert data["monitor_limits"]["targets"] == 4
    assert "token" not in data and "state_dir" not in data
    assert AUTH["Authorization"][7:] not in response.text
    assert (
        client.put(
            "/api/v1/settings/server", json={"allowed_networks": ["0.0.0.0/0"]}
        ).status_code
        == 405
    )
    assert (
        client.get("/api/v1/settings/server", headers={"Authorization": ""}).status_code
        == 401
    )


@pytest.mark.parametrize(
    "operation,body,expected",
    [
        ("address", {"address": "2001:db8::1"}, ("version", 6)),
        (
            "cidr",
            {"networks": ["192.0.2.0/25", "192.0.2.128/25"]},
            ("collapsed", ["192.0.2.0/24"]),
        ),
        (
            "cidr",
            {"networks": ["192.0.2.0/24"], "new_prefix": 25},
            ("subnets", ["192.0.2.0/25", "192.0.2.128/25"]),
        ),
        (
            "vlsm",
            {"network": "192.0.2.0/24", "requirements": [100, 50]},
            ("pool", "192.0.2.0/24"),
        ),
    ],
)
def test_dashboard_ip_adapters_reuse_engine_and_persist(
    client, operation, body, expected
):
    response = client.post("/api/v1/addressing/" + operation, json=body)
    assert response.status_code == 200
    key, value = expected
    assert response.json()["data"][key] == value
    page = client.get("/api/v1/diagnostics/history").json()
    assert page["items"][0]["data"]["kind"] == operation


@pytest.mark.parametrize(
    "operation,body",
    [
        ("cidr", {"networks": []}),
        ("cidr", {"networks": ["192.0.2.0/24"], "new_prefix": True}),
        ("vlsm", {"network": "::/0", "requirements": [True]}),
        ("vlsm", {"network": "::/0", "requirements": []}),
        ("address", {"address": "127.0.0.1", "command": "id"}),
    ],
)
def test_dashboard_calculation_schema_rejects_invalid_input(client, operation, body):
    assert client.post("/api/v1/addressing/" + operation, json=body).status_code == 422
    assert client.get("/api/v1/diagnostics/history").json()["total"] == 0


def test_packet_filters_are_forwarded_to_existing_engine(client, monkeypatch):
    calls = []

    def analyze(path, **kwargs):
        calls.append(kwargs)
        return {"examined": 0, "packets": [], "statistics": {}}

    monkeypatch.setattr(api.packets, "analyze", analyze)
    response = client.post(
        "/api/v1/packets/analyze",
        json={
            "pcap_base64": base64.b64encode(b"synthetic").decode(),
            "count": 3,
            "protocol": "TCP",
            "host": HOST,
            "port": 443,
        },
    )
    assert response.status_code == 200
    assert calls == [{"count": 3, "protocol": "TCP", "host": HOST, "port": 443}]


def test_dashboard_static_files_public_but_api_stays_private(
    api_environment, tmp_path, monkeypatch
):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text('<html lang="pt-BR">Dashboard</html>')
    assets = dist / "assets"
    assets.mkdir()
    (assets / "app.js").write_text('console.log("static");')
    monkeypatch.setattr(api, "WEB_DIST", dist)
    with TestClient(api.create_app(api_environment)) as client:
        response = client.get("/ui/")
        assert response.status_code == 200
        assert "Dashboard" in response.text
        assert "script-src 'self'" in response.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert client.get("/ui/assets/app.js").status_code == 200
        assert client.get("/ui/%2e%2e/api.py").status_code in {401, 404}
        assert client.post("/ui/").status_code == 401
        assert client.get("/api/v1/settings/server").status_code == 401
        assert client.get("/api/v1/devices").status_code == 401
        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "content-security-policy" not in docs.headers


def test_vlsm_decimal_text_preserves_ipv6_demands_exactly(client):
    requested = "18446744073709551617"
    response = client.post(
        "/api/v1/addressing/vlsm",
        json={
            "network": "2001:db8::/32",
            "requirements": [requested],
        },
    )
    assert response.status_code == 200
    assert response.json()["data"]["allocations"][0]["requested_hosts"] == int(
        requested
    )
    for invalid in ["-1", "1.5", "1e3", "0", "x", "1" * 40]:
        assert (
            client.post(
                "/api/v1/addressing/vlsm",
                json={
                    "network": "2001:db8::/32",
                    "requirements": [invalid],
                },
            ).status_code
            == 422
        )


def test_packet_flow_tuples_normalized_before_response_and_commit(client):
    frame = bytes.fromhex(
        "0200000000020200000000010800450000280000000040060000"
        "c0000201c00002023039005000000001000000005002100000000000"
    )
    pcap = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    pcap += struct.pack("<IIII", 1, 0, len(frame), len(frame)) + frame
    response = client.post(
        "/api/v1/packets/analyze",
        json={
            "pcap_base64": base64.b64encode(pcap).decode(),
            "protocol": "TCP",
            "host": HOST,
            "port": 80,
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()["data"]
    assert result["statistics"]["protocols"]["TCP"]["packets"] == 1
    assert result["statistics"]["flows"][0]["endpoints"] == [
        ["192.0.2.1", 12345],
        ["192.0.2.2", 80],
    ]
    history = client.get("/api/v1/diagnostics/history").json()
    assert history["total"] == 1
    assert history["items"][0]["data"]["result"] == result
