"""Bounded, explicitly authorized active network diagnostics."""

from __future__ import annotations

import ipaddress
import json
import re
import time
from pathlib import Path
from typing import Any

from netatlas.interfaces import (
    DiagnosticsError,
    _number,
    _run,
    default_gateway,
    list_interfaces,
)

_HOST_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
_RTT = re.compile(r"\btime[=<]([0-9]+(?:\.[0-9]+)?)\s*ms\b")
_RECEIVED = re.compile(r"\b(\d+)\s+(?:packets?\s+)?received\b")


def validate_destination(destination: str) -> str:
    """Accept a single unicast IP address or a syntactically valid DNS name."""
    if not destination or len(destination) > 253 or destination != destination.strip():
        raise DiagnosticsError("destino inválido")
    try:
        address = ipaddress.ip_address(destination)
    except ValueError:
        name = destination.removesuffix(".")
        if not name or any(
            not _HOST_LABEL.fullmatch(label) for label in name.split(".")
        ):
            raise DiagnosticsError(
                "destino inválido: use IP unicast ou nome DNS"
            ) from None
        return destination
    if (
        address.is_multicast
        or address.is_unspecified
        or (address.version == 4 and address.is_reserved)
    ):
        raise DiagnosticsError("destino deve ser um endereço unicast")
    return destination


def _family(destination: str) -> list[str]:
    try:
        address = ipaddress.ip_address(destination)
    except ValueError:
        return []
    return ["-6" if address.version == 6 else "-4"]


def ping(
    destination: str, count: int = 4, interval: float = 1.0, timeout: int = 2
) -> dict[str, Any]:
    """Send bounded ICMP Echo probes with the system ping command."""
    validate_destination(destination)
    if not 1 <= count <= 10:
        raise DiagnosticsError("count deve estar entre 1 e 10")
    if not 0.2 <= interval <= 5:
        raise DiagnosticsError("interval deve estar entre 0.2 e 5 segundos")
    if not 1 <= timeout <= 10:
        raise DiagnosticsError("timeout deve estar entre 1 e 10 segundos")
    command = [
        "ping",
        "-n",
        *_family(destination),
        "-c",
        str(count),
        "-i",
        str(interval),
        "-W",
        str(timeout),
        "--",
        destination,
    ]
    result = _run(command, timeout=count * (interval + timeout) + 3)
    if result.returncode not in (0, 1):
        raise DiagnosticsError(
            f"ping falhou: {(result.stderr or result.stdout).strip()}"
        )
    samples = [float(match) for match in _RTT.findall(result.stdout)]
    received = _RECEIVED.search(result.stdout)
    if received is None:
        raise DiagnosticsError("não foi possível interpretar o resumo do ping")
    received_count = int(received.group(1))
    if received_count > count:
        raise DiagnosticsError("resumo do ping inconsistente")
    variation = (
        sum(abs(b - a) for a, b in zip(samples, samples[1:], strict=False))
        / (len(samples) - 1)
        if len(samples) > 1
        else None
    )
    return {
        "destination": destination,
        "sent": count,
        "received": received_count,
        "packet_loss_percent": 100 * (count - received_count) / count,
        "rtt_min_ms": min(samples, default=None),
        "rtt_avg_ms": sum(samples) / len(samples) if samples else None,
        "rtt_max_ms": max(samples, default=None),
        "delay_variation_ms": variation,
        "delay_variation_method": (
            "média das diferenças absolutas entre RTTs consecutivos recebidos"
        ),
        "note": "Ausência de resposta ICMP não prova que o destino está desligado.",
    }


def _byte_counters(sysfs: Path) -> dict[str, tuple[int, int]]:
    values = {}
    for entry in sysfs.iterdir():
        rx = _number(entry / "statistics" / "rx_bytes")
        tx = _number(entry / "statistics" / "tx_bytes")
        if rx is not None and tx is not None:
            values[entry.name] = (rx, tx)
    return values


def observed_rates(
    duration: float = 1.0, sysfs: Path = Path("/sys/class/net")
) -> list[dict[str, Any]]:
    """Sample interface byte counters and calculate observed bit rates."""
    if not 0.2 <= duration <= 10:
        raise DiagnosticsError("duration deve estar entre 0.2 e 10 segundos")
    if not sysfs.is_dir():
        raise DiagnosticsError("contadores Linux indisponíveis")
    start = _byte_counters(sysfs)
    start_time = time.monotonic()
    time.sleep(duration)
    elapsed = time.monotonic() - start_time
    end = _byte_counters(sysfs)
    return [
        {
            "interface": name,
            "interval_seconds": elapsed,
            "rx_bits_per_second": 8 * (end[name][0] - rx) / elapsed,
            "tx_bits_per_second": 8 * (end[name][1] - tx) / elapsed,
        }
        for name, (rx, tx) in start.items()
        if name in end and end[name][0] >= rx and end[name][1] >= tx
    ]


def throughput(
    destination: str,
    port: int = 5201,
    duration: int = 5,
    bitrate_mbps: float = 10.0,
) -> dict[str, Any]:
    """Measure TCP throughput against an operator-controlled iperf3 server."""
    validate_destination(destination)
    if not 1 <= port <= 65535:
        raise DiagnosticsError("port deve estar entre 1 e 65535")
    if not 1 <= duration <= 10:
        raise DiagnosticsError("duration deve estar entre 1 e 10 segundos")
    if not 0.1 <= bitrate_mbps <= 100:
        raise DiagnosticsError("bitrate_mbps deve estar entre 0.1 e 100")
    command = [
        "iperf3",
        "-J",
        "-c",
        destination,
        *_family(destination),
        "-p",
        str(port),
        "-t",
        str(duration),
        "-b",
        str(int(bitrate_mbps * 1_000_000)),
    ]
    result = _run(command, timeout=duration + 8)
    if result.returncode != 0:
        raise DiagnosticsError(
            f"iperf3 falhou: {(result.stderr or result.stdout).strip()}"
        )
    try:
        report = json.loads(result.stdout)
        if "error" in report:
            raise DiagnosticsError(f"iperf3 falhou: {report['error']}")
        sent = report["end"]["sum_sent"]["bits_per_second"]
        received = report["end"]["sum_received"]["bits_per_second"]
    except (ValueError, KeyError, TypeError) as exc:
        raise DiagnosticsError("resposta JSON inválida do iperf3") from exc
    return {
        "destination": destination,
        "port": port,
        "duration_seconds": duration,
        "target_bitrate_bits_per_second": int(bitrate_mbps * 1_000_000),
        "protocol": "TCP",
        "sent_bits_per_second": sent,
        "received_bits_per_second": received,
    }


def performance(destination: str, count: int = 4) -> dict[str, Any]:
    """Combine local inventory, gateway, ICMP and observed interface rates."""
    return {
        "interfaces": list_interfaces(),
        "default_routes": default_gateway(),
        "connectivity": ping(destination, count=count),
        "interface_rates": observed_rates(),
        "rate_note": (
            "Taxa observada inclui todo o tráfego da interface durante a amostra; "
            "não é velocidade nominal nem throughput do destino."
        ),
    }
