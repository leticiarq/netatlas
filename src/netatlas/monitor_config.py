"""Strict, bounded configuration for explicitly scoped periodic monitoring."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from netatlas.interfaces import DiagnosticsError
from netatlas.protocol_support import validate_host, validate_port


def number(value: Any, name: str, low: float, high: float) -> float:
    """Require a finite JSON number in an inclusive range (excluding bool)."""
    if (
        type(value) not in (int, float)
        or not low <= value <= high
        or not math.isfinite(value)
    ):
        raise DiagnosticsError(f"{name} deve estar entre {low} e {high}")
    return value


def integer(value: Any, name: str, low: int, high: int) -> int:
    """Require an actual integer in range."""
    if type(value) is not int:
        raise DiagnosticsError(f"{name} deve ser inteiro")
    number(value, name, low, high)
    return value


def interface_name(value: Any) -> str:
    """Validate a local interface identifier, never a command-line option."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,14}", value
    ):
        raise DiagnosticsError("nome de interface inválido")
    return value


def _object(value: Any, allowed: set[str], name: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - allowed:
        raise DiagnosticsError(f"{name}: objeto inválido ou campos desconhecidos")
    return value


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise DiagnosticsError(f"{name} deve ser booleano")
    return value


@dataclass(frozen=True)
class Service:
    """One authorized endpoint, with an explicit expected policy."""

    protocol: str
    port: int
    expected: str = "available"
    min_tls_version: str = "TLSv1.2"


@dataclass(frozen=True)
class Target:
    """One authorized host and its explicitly listed services."""

    host: str
    icmp: bool = True
    services: tuple[Service, ...] = ()


@dataclass(frozen=True)
class Thresholds:
    """Absolute limits and a relative RTT baseline; all policy is operator chosen."""

    latency_ms: float = 100
    loss_percent: float = 20
    utilization_percent: float = 80
    tls_expiry_days: float = 30
    latency_factor: float = 2
    consecutive: int = 2
    require_tls: bool = False


@dataclass(frozen=True)
class MonitorConfig:
    """Bounded collection scope, cadence, retention and alert policy."""

    targets: tuple[Target, ...] = ()
    interfaces: tuple[str, ...] = ()
    neighbors: bool = False
    wireless: bool = False
    interval_seconds: float = 60
    timeout_seconds: float = 2
    retention_days: int = 7
    max_samples: int = 1000
    thresholds: Thresholds = Thresholds()


def parse_config(raw: Any) -> MonitorConfig:
    """Validate every entry before any traffic or state write is possible."""
    raw = _object(raw, set(MonitorConfig.__dataclass_fields__), "configuração")
    interfaces = raw.get("interfaces", [])
    if not isinstance(interfaces, (list, tuple)) or len(interfaces) > 8:
        raise DiagnosticsError("interfaces requer lista com até 8 itens")
    interfaces = tuple(interface_name(item) for item in interfaces)
    if len(set(interfaces)) != len(interfaces):
        raise DiagnosticsError("interfaces repetidas")
    targets = raw.get("targets", [])
    if not isinstance(targets, (list, tuple)) or len(targets) > 16:
        raise DiagnosticsError("targets requer lista com até 16 itens")
    parsed = []
    endpoints = set()
    for target in targets:
        target = _object(target, {"host", "icmp", "services"}, "destino")
        if not isinstance(target.get("host"), str):
            raise DiagnosticsError("destino requer host")
        host = validate_host(target["host"])
        services = target.get("services", [])
        if not isinstance(services, (list, tuple)) or len(services) > 8:
            raise DiagnosticsError("services requer lista com até 8 itens")
        entries = []
        for service in services:
            service = _object(service, set(Service.__dataclass_fields__), "serviço")
            protocol = service.get("protocol")
            if protocol not in ("tcp", "tls", "udp_dns"):
                raise DiagnosticsError("serviço requer protocol tcp, tls ou udp_dns")
            port = validate_port(service.get("port"))
            expected = service.get("expected", "available")
            version = service.get("min_tls_version", "TLSv1.2")
            if expected not in ("available", "closed") or version not in (
                "TLSv1.2",
                "TLSv1.3",
            ):
                raise DiagnosticsError("política de serviço inválida")
            if expected == "closed" and protocol != "tcp":
                raise DiagnosticsError("expected closed requer protocolo tcp")
            key = (host, protocol, port)
            if key in endpoints:
                raise DiagnosticsError("serviço repetido")
            endpoints.add(key)
            entries.append(Service(protocol, port, expected, version))
        icmp = _boolean(target.get("icmp", True), "icmp")
        if not icmp and not entries:
            raise DiagnosticsError("destino requer ICMP ou serviço")
        parsed.append(Target(host, icmp, tuple(entries)))
    if len({t.host for t in parsed}) != len(parsed) or len(endpoints) > 32:
        raise DiagnosticsError("hosts repetidos ou mais de 32 serviços")
    if not parsed and not interfaces:
        raise DiagnosticsError("configure destinos ou interfaces")
    flags = {
        key: _boolean(raw.get(key, False), key) for key in ("neighbors", "wireless")
    }
    if any(flags.values()) and not interfaces:
        raise DiagnosticsError("neighbors/wireless requer interfaces explícitas")
    limits = _object(
        raw.get("thresholds", {}), set(Thresholds.__dataclass_fields__), "thresholds"
    )
    thresholds = Thresholds(
        latency_ms=number(limits.get("latency_ms", 100), "latency_ms", 0.1, 60000),
        loss_percent=number(limits.get("loss_percent", 20), "loss_percent", 0, 100),
        utilization_percent=number(
            limits.get("utilization_percent", 80), "utilization_percent", 0, 100
        ),
        tls_expiry_days=number(
            limits.get("tls_expiry_days", 30), "tls_expiry_days", 0, 365
        ),
        latency_factor=number(
            limits.get("latency_factor", 2), "latency_factor", 1.1, 100
        ),
        consecutive=integer(limits.get("consecutive", 2), "consecutive", 1, 10),
        require_tls=_boolean(limits.get("require_tls", False), "require_tls"),
    )
    return MonitorConfig(
        tuple(parsed),
        interfaces,
        **flags,
        interval_seconds=number(
            raw.get("interval_seconds", 60), "interval_seconds", 5, 86400
        ),
        timeout_seconds=number(
            raw.get("timeout_seconds", 2), "timeout_seconds", 0.2, 10
        ),
        retention_days=integer(raw.get("retention_days", 7), "retention_days", 1, 90),
        max_samples=integer(raw.get("max_samples", 1000), "max_samples", 1, 10000),
        thresholds=thresholds,
    )
