"""Browser-to-ASGI test transport over stdio; no INET socket is permitted."""

import base64
import json
import os
import socket
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from netatlas import api
from netatlas.api_settings import Settings

TOKEN = "synthetic-browser-session-" * 2
ORIGINAL_SOCKET = socket.socket
AI = os.environ.get("NETATLAS_TEST_AI") == "1"
OBSERVED = os.environ.get("NETATLAS_TEST_SCENARIO") == "observed"


def synthetic_tls(*args, **kwargs):
    return {
        "status": "verified",
        "version": "TLSv1.3",
        "chain_verified": True,
        "hostname_verified": True,
        "elapsed_ms": 10,
        "not_after": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        "expires_in_days": 2,
    }


def synthetic_sample(config, stop):
    return {
        "at": datetime.now(UTC).isoformat(),
        "targets": [
            {
                "host": "192.0.2.1",
                "icmp": {
                    "status": "replied",
                    "sent": 3,
                    "received": 3,
                    "packet_loss_percent": 0,
                    "rtt_avg_ms": 180,
                    "rtt_min_ms": 180,
                    "rtt_max_ms": 180,
                },
                "services": [
                    {
                        "protocol": "tcp",
                        "port": 80,
                        "status": "connected",
                        "connect_ms": 2,
                    },
                    {
                        "protocol": "tls",
                        "port": 443,
                        "status": "verified",
                        "version": "TLSv1.3",
                        "expires_in_days": 2,
                        "elapsed_ms": 10,
                    },
                ],
            }
        ],
        "interfaces": [
            {
                "interface": "synthetic0",
                "status": "available",
                "state": "up",
                "link_speed_mbps": 100,
                "rx_bits_per_second": 1000000,
                "tx_bits_per_second": 200000,
                "utilization_percent": 1,
            }
        ],
        "neighbors": [
            {"interface": "synthetic0", "ip": "192.0.2.1", "mac": "02:00:00:00:00:01"}
        ],
        "wireless": [],
        "limitations": ["Fixture sintética restrita aos testes."],
    }


class SyntheticModel:
    """Scripted stand-in for the local Ollama model: browser tests never reach it.

    Its answers deliberately include an unknown citation, an invented page and
    markup, so the browser test sees the backend validation and text escaping.
    """

    external = False

    def __init__(self, **kwargs):
        self.model = kwargs.get("model", "qwen3-vl:2b-instruct")

    def status(self):
        return {"available": True, "model": self.model, "parameters": "1.7B",
                "loaded": False}  # fmt: skip

    def unload(self):
        return None

    def complete(self, messages, **kwargs):
        return '{"termos": ["controle de fluxo"]}'

    def chat(self, messages, *, cancel=None, usage=None, **kwargs):
        context = messages[-1]["content"]
        if "<diagnostico>" in context:
            text = (
                "O destino respondeu ao ICMP com RTT de 180 ms [fonte-01]. "
                "Hipótese: distância ou fila; não é uma conclusão."
            )
        else:
            # Restate the first source (so its citation is supported), then add
            # an unknown source, an invented page and markup.
            body = context.split('<fonte id="fonte-01">', 1)[1].split("\n", 2)[2]
            text = (
                "**Resumo:** " + " ".join(body.split()[:20]) + " [fonte-01]. "
                "Veja a página 999 [fonte-07]. <img src=x onerror=alert(1)>"
            )
        for word in text.split(" "):
            yield word + " "


def unix_only(family: int = socket.AF_INET, *args, **kwargs):
    if family != socket.AF_UNIX:
        raise AssertionError("browser bridge attempted an INET socket")
    return ORIGINAL_SOCKET(family, *args, **kwargs)


def no_resolution(*args, **kwargs):
    raise AssertionError("browser bridge attempted DNS resolution")


with (
    tempfile.TemporaryDirectory(prefix="netatlas-browser-") as directory,
    patch.object(socket, "socket", unix_only),
    patch.object(socket, "getaddrinfo", no_resolution),
    patch.object(os, "geteuid", lambda: 1000),
    patch.object(api, "list_interfaces", lambda: []),
    patch.object(api, "default_gateway", lambda: []),
    patch.object(api.monitoring, "_collect", synthetic_sample),
    patch.object(api.protocols, "tls_check", synthetic_tls),
    patch.object(api, "OllamaClient", SyntheticModel),
    # The synthetic model needs no RAM: do not depend on the host's free memory.
    patch("netatlas.atlas.service.available_memory_mb", lambda: 8000),
):
    settings = Settings(
        state_dir=Path(directory),
        atlas_ai_enabled=AI,
        token=TOKEN,
        allowed_networks=["192.0.2.0/24"] if OBSERVED else [],
        allowed_ports=[80, 443] if OBSERVED else [],
        requests_per_minute=600,
    )
    with TestClient(api.create_app(settings), client=("127.0.0.1", 50000)) as client:
        if OBSERVED:
            headers = {"Authorization": "Bearer " + TOKEN}
            config = {
                "targets": [
                    {
                        "host": "192.0.2.1",
                        "services": [
                            {"protocol": "tcp", "port": 80, "expected": "closed"},
                            {"protocol": "tls", "port": 443},
                        ],
                    }
                ],
                "interfaces": ["synthetic0"],
                "neighbors": True,
                "thresholds": {"consecutive": 1},
            }
            saved = client.put(
                "/api/v1/settings/monitor", json={"config": config}, headers=headers
            )
            assert saved.status_code == 200
            collected = client.post("/api/v1/monitoring/run", headers=headers)
            assert collected.status_code == 200
        for line in sys.stdin:
            try:
                request = json.loads(line)
                result = client.request(
                    request["method"],
                    request["path"],
                    headers=request.get("headers", {}),
                    content=request.get("body"),
                )
                # Base64 keeps fonts, images and icons byte-exact.
                reply = {
                    "status": result.status_code,
                    "headers": dict(result.headers),
                    "body": base64.b64encode(result.content).decode(),
                }
            except Exception:
                reply = {
                    "status": 500,
                    "headers": {},
                    "body": base64.b64encode(
                        b'{"error":"test bridge failure"}'
                    ).decode(),
                }
            print(json.dumps(reply), flush=True)
