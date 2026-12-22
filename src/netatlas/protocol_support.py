"""Validation and shared time budgets for explicitly authorized diagnostics."""

from __future__ import annotations

import ipaddress
import math
import re
import socket
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import SplitResult, urlsplit

from netatlas.interfaces import DiagnosticsError


class Deadline:
    """One monotonic budget shared by resolution, connection and response reads."""

    def __init__(self, timeout: float) -> None:
        if not math.isfinite(timeout) or not 0.2 <= timeout <= 10:
            raise DiagnosticsError("timeout deve estar entre 0.2 e 10 segundos")
        self.end = time.monotonic() + timeout

    def remaining(self) -> float:
        """Return the remaining budget or fail instead of extending a timeout."""
        remaining = self.end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("tempo total esgotado")
        return remaining


def authorize(authorized: bool) -> None:
    """Require the operator's explicit authorization before any network work."""
    if authorized is not True:
        raise DiagnosticsError(
            "diagnóstico requer autorização explícita (--authorized)"
        )


def validate_host(host: str) -> str:
    """Validate one ASCII DNS name or unicast IP, including loopback for labs."""
    if not host or len(host) > 253 or any(ord(char) <= 32 for char in host):
        raise DiagnosticsError("host inválido")
    if "%" in host:
        raise DiagnosticsError("zonas IPv6 não são suportadas neste comando")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        name = host.removesuffix(".")
        if (
            not name
            or all(char in "0123456789." for char in name)
            or any(
                not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", part)
                for part in name.split(".")
            )
        ):
            raise DiagnosticsError("host inválido: use IP ou nome DNS ASCII") from None
        return name.lower()
    effective = (
        address.ipv4_mapped
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped
        else address
    )
    if (
        effective.is_unspecified
        or effective.is_multicast
        or (effective.version == 4 and effective.is_reserved)
    ):
        raise DiagnosticsError("destino deve ser IP unicast")
    return str(address)


def validate_port(port: int) -> int:
    """Validate a single TCP or UDP service port."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise DiagnosticsError("porta deve estar entre 1 e 65535")
    return port


@dataclass(frozen=True)
class WebTarget:
    """Validated HTTP request target; credentials and automatic redirects excluded."""

    parts: SplitResult
    host: str
    port: int
    path: str
    host_header: str


def web_target(url: str) -> WebTarget:
    """Accept bounded ASCII HTTP(S) URLs without userinfo or header injection."""
    if len(url) > 2048 or any(ord(char) <= 32 or ord(char) > 126 for char in url):
        raise DiagnosticsError(
            "URL deve ser ASCII, sem espaços/controles e até 2048 caracteres"
        )
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("esquema ou host inválido")
        if parts.username is not None or parts.password is not None:
            raise ValueError("credenciais na URL não são aceitas")
        host = validate_host(parts.hostname)
        port = validate_port(
            parts.port
            if parts.port is not None
            else (443 if parts.scheme == "https" else 80)
        )
    except ValueError as exc:
        raise DiagnosticsError(f"URL inválida: {exc}") from exc
    authority = f"[{host}]" if ":" in host else host
    if port != (443 if parts.scheme == "https" else 80):
        authority += f":{port}"
    return WebTarget(
        parts,
        host,
        port,
        (parts.path or "/") + (f"?{parts.query}" if parts.query else ""),
        authority,
    )


def failure(exc: Exception) -> dict[str, Any]:
    """Describe an observed failure without inferring an unobserved root cause."""
    if isinstance(exc, TimeoutError):
        status = "timeout"
    elif isinstance(exc, ConnectionRefusedError):
        status = "refused"
    else:
        status = "error"
    return {"status": status, "error": str(exc)[:512]}


def connect(ip: str, port: int, deadline: Deadline) -> socket.socket:
    """Connect directly to one already resolved IP, avoiding hidden DNS lookups."""
    address = ipaddress.ip_address(ip)
    family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
    connection = socket.socket(family, socket.SOCK_STREAM)
    try:
        connection.settimeout(deadline.remaining())
        endpoint = (
            (str(address), port, 0, 0) if address.version == 6 else (str(address), port)
        )
        connection.connect(endpoint)
        return connection
    except BaseException:
        connection.close()
        raise
