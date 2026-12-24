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
):
    settings = Settings(
        state_dir=Path(directory),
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
