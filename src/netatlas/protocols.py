"""Explicit TCP, protocol-specific UDP, HTTP and verified TLS diagnostics."""

from __future__ import annotations

import http.client
import io
import secrets
import socket
import ssl
import time
from datetime import UTC, datetime
from typing import Any

import dns.exception
import dns.flags
import dns.rcode

from netatlas import dns_protocol
from netatlas.diagnostics import ping
from netatlas.interfaces import DiagnosticsError
from netatlas.protocol_support import (
    Deadline,
    WebTarget,
    authorize,
    connect,
    failure,
    validate_host,
    validate_port,
    web_target,
)


def tcp_check(
    host: str,
    port: int,
    *,
    authorized: bool = False,
    timeout: float = 5,
) -> dict[str, Any]:
    """Resolve a host and time one TCP connection, without sending application data."""
    authorize(authorized)
    host, port = validate_host(host), validate_port(port)
    deadline = Deadline(timeout)
    resolution = dns_protocol.resolve_host(host, deadline)
    report = {"host": host, "port": port, "dns": resolution}
    if not resolution["addresses"]:
        return {**report, "status": "dns_error"}
    ip = resolution["addresses"][0]
    start = time.monotonic()
    try:
        with connect(ip, port, deadline):
            status = {"status": "connected"}
    except OSError as exc:
        status = failure(exc)
    return {
        **report,
        **status,
        "address": ip,
        "connect_ms": (time.monotonic() - start) * 1000,
    }


def udp_check(
    host: str,
    port: int,
    *,
    authorized: bool = False,
    timeout: float = 5,
    protocol: str = "dns",
    domain: str = "example.test",
) -> dict[str, Any]:
    """Confirm a DNS or nonce echo response; silence remains inconclusive."""
    authorize(authorized)
    host, port = validate_host(host), validate_port(port)
    if protocol not in ("dns", "echo"):
        raise DiagnosticsError("UDP requer protocolo dns ou echo")
    domain = validate_host(domain)
    deadline = Deadline(timeout)
    resolution = dns_protocol.resolve_host(host, deadline)
    report = {"host": host, "port": port, "protocol": protocol, "dns": resolution}
    if not resolution["addresses"]:
        return {**report, "status": "dns_error"}
    ip = resolution["addresses"][0]
    start = time.monotonic()
    try:
        if protocol == "dns":
            response = dns_protocol.exchange(
                domain, "A", ip, port, deadline, udp_only=True
            )
            result = {
                "status": "confirmed",
                "rcode": dns.rcode.to_text(response.rcode()),
                "truncated": bool(response.flags & dns.flags.TC),
            }
        else:
            family = socket.AF_INET6 if ":" in ip else socket.AF_INET
            with socket.socket(family, socket.SOCK_DGRAM) as channel:
                channel.settimeout(deadline.remaining())
                channel.connect(
                    (ip, port, 0, 0) if family == socket.AF_INET6 else (ip, port)
                )
                payload = secrets.token_bytes(16)
                channel.send(payload)
                channel.settimeout(deadline.remaining())
                response = channel.recv(1025)
                result = {
                    "status": "confirmed" if response == payload else "inconclusive",
                    "reason": "echo_matched"
                    if response == payload
                    else "unexpected_response",
                }
    except (OSError, dns.exception.DNSException) as exc:
        result = {
            "status": "inconclusive",
            "reason": "timeout"
            if isinstance(exc, (TimeoutError, dns.exception.Timeout))
            else type(exc).__name__,
        }
    return {
        **report,
        **result,
        "address": ip,
        "elapsed_ms": (time.monotonic() - start) * 1000,
        "note": (
            "Silêncio UDP não confirma porta aberta, fechada ou dispositivo desligado."
        ),
    }


def _tls_session(
    channel: socket.socket, host: str, deadline: Deadline
) -> ssl.SSLSocket:
    context = ssl.create_default_context()
    channel.settimeout(deadline.remaining())
    secured = context.wrap_socket(
        channel, server_hostname=host, do_handshake_on_connect=False
    )
    try:
        secured.settimeout(deadline.remaining())
        secured.do_handshake()
        return secured
    except BaseException:
        secured.close()
        raise


def _certificate(channel: ssl.SSLSocket) -> dict[str, Any]:
    try:
        certificate = channel.getpeercert()
        before = datetime.fromtimestamp(
            ssl.cert_time_to_seconds(certificate["notBefore"]), UTC
        )
        after = datetime.fromtimestamp(
            ssl.cert_time_to_seconds(certificate["notAfter"]), UTC
        )
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        raise DiagnosticsError(
            "não foi possível ler a validade do certificado"
        ) from exc
    return {
        "status": "verified",
        "hostname_verified": True,
        "chain_verified": True,
        "version": channel.version(),
        "not_before": before.isoformat(),
        "not_after": after.isoformat(),
        "expires_in_days": (after - datetime.now(UTC)).total_seconds() / 86400,
    }


def _tls_failure(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, ssl.SSLCertVerificationError):
        return {
            "status": "certificate_invalid",
            "hostname_verified": False,
            "chain_verified": False,
            "verify_code": exc.verify_code,
            "error": exc.verify_message[:512],
        }
    if isinstance(exc, ssl.SSLError):
        return {"status": "handshake_error", "error": str(exc)[:512]}
    return failure(exc)


def tls_check(
    host: str,
    *,
    port: int = 443,
    authorized: bool = False,
    timeout: float = 5,
) -> dict[str, Any]:
    """Validate server chain, hostname and dates using the system trust store."""
    authorize(authorized)
    host, port = validate_host(host), validate_port(port)
    deadline = Deadline(timeout)
    resolution = dns_protocol.resolve_host(host, deadline)
    report = {"host": host, "port": port, "dns": resolution}
    if not resolution["addresses"]:
        return {**report, "status": "dns_error"}
    ip = resolution["addresses"][0]
    start = time.monotonic()
    try:
        with connect(ip, port, deadline) as channel:
            with _tls_session(channel, host, deadline) as secured:
                result = _certificate(secured)
    except (OSError, DiagnosticsError) as exc:
        result = _tls_failure(exc)
    return {
        **report,
        **result,
        "address": ip,
        "elapsed_ms": (time.monotonic() - start) * 1000,
    }


class _WireReader(io.RawIOBase):
    def __init__(self, channel: socket.socket, deadline: Deadline, limit: int) -> None:
        self.channel, self.deadline, self.limit = channel, deadline, limit

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: bytearray) -> int:
        if self.limit <= 0:
            raise DiagnosticsError("resposta HTTP excede limite de bytes recebidos")
        self.channel.settimeout(self.deadline.remaining())
        received = self.channel.recv_into(memoryview(buffer)[: self.limit])
        self.limit -= received
        return received


class _HeaderReader(io.BufferedReader):
    header_bytes = 0

    def readline(self, size: int = -1) -> bytes:
        line = super().readline(min(size, 16385) if size >= 0 else 16385)
        self.header_bytes += len(line)
        if self.header_bytes > 16384:
            raise DiagnosticsError("cabeçalhos HTTP excedem 16 KiB")
        return line


class _HTTPAdapter:
    def __init__(
        self, channel: socket.socket, deadline: Deadline, max_bytes: int
    ) -> None:
        self.reader = _HeaderReader(
            _WireReader(channel, deadline, 16384 + max_bytes + 4097)
        )

    def makefile(self, mode: str) -> _HeaderReader:
        return self.reader


_HEADERS = {
    "content-type",
    "content-length",
    "location",
    "server",
    "strict-transport-security",
    "cache-control",
    "content-encoding",
}


def _http_response(
    channel: socket.socket, target: WebTarget, deadline: Deadline, max_bytes: int
) -> dict[str, Any]:
    request = (
        f"GET {target.path} HTTP/1.1\r\nHost: {target.host_header}\r\n"
        "User-Agent: NetAtlas/0.1\r\nAccept: */*\r\n"
        "Accept-Encoding: identity\r\nConnection: close\r\n\r\n"
    ).encode("ascii")
    start = time.monotonic()
    channel.settimeout(deadline.remaining())
    channel.sendall(request)
    adapter = _HTTPAdapter(channel, deadline, max_bytes)
    try:
        with http.client.HTTPResponse(adapter) as response:
            response.begin()
            headers_ms = (time.monotonic() - start) * 1000
            headers = {
                name: value[:2048]
                for name in _HEADERS
                if (value := response.getheader(name)) is not None
            }
            report = {
                "status": "responded",
                "http_status": response.status,
                "headers": headers,
                "headers_ms": headers_ms,
                "redirect": 300 <= response.status < 400 and "location" in headers,
                "redirect_followed": False,
            }
            declared_length = response.length
            try:
                body = response.read(max_bytes + 1)
                report.update(
                    {
                        "body_bytes_sampled": min(len(body), max_bytes),
                        "body_limited": len(body) > max_bytes,
                        "body_incomplete": declared_length is not None
                        and len(body) < min(declared_length, max_bytes + 1),
                    }
                )
            except (OSError, http.client.HTTPException, DiagnosticsError) as exc:
                report.update({**failure(exc), "body_incomplete": True})
            report["elapsed_ms"] = (time.monotonic() - start) * 1000
            return report
    finally:
        adapter.reader.close()


def _web_exchange(
    target: WebTarget, deadline: Deadline, max_bytes: int, *, connectivity: bool
) -> dict[str, Any]:
    resolution = dns_protocol.resolve_host(target.host, deadline)
    stages: dict[str, Any] = {
        "dns": resolution,
        "connectivity": {"status": "not_tested"},
        "tcp": {"status": "skipped"},
        "tls": {
            "status": "skipped" if target.parts.scheme == "https" else "not_applicable"
        },
        "http": {"status": "skipped"},
    }
    if not resolution["addresses"]:
        return stages
    ip = resolution["addresses"][0]
    stages["selected_address"] = ip
    if connectivity:
        icmp_start = time.monotonic()
        try:
            # The subprocess is bounded independently; only one ICMP Echo is sent.
            result = ping(ip, count=1, timeout=1)
            stages["connectivity"] = {
                "status": "replied" if result["received"] else "inconclusive",
                **result,
            }
        except DiagnosticsError as exc:
            stages["connectivity"] = {"status": "unavailable", "error": str(exc)[:512]}
        finally:
            # ICMP has a separate process budget; preserve the service time budget.
            deadline.end += time.monotonic() - icmp_start
    start = time.monotonic()
    try:
        channel = connect(ip, target.port, deadline)
    except OSError as exc:
        stages["tcp"] = {
            **failure(exc),
            "connect_ms": (time.monotonic() - start) * 1000,
        }
        return stages
    stages["tcp"] = {
        "status": "connected",
        "connect_ms": (time.monotonic() - start) * 1000,
    }
    with channel:
        secured = None
        if target.parts.scheme == "https":
            start = time.monotonic()
            try:
                secured = _tls_session(channel, target.host, deadline)
                stages["tls"] = {
                    **_certificate(secured),
                    "handshake_ms": (time.monotonic() - start) * 1000,
                }
            except (OSError, DiagnosticsError) as exc:
                stages["tls"] = _tls_failure(exc)
                if secured:
                    secured.close()
                return stages
        try:
            stages["http"] = _http_response(
                secured or channel, target, deadline, max_bytes
            )
        except (OSError, http.client.HTTPException, DiagnosticsError) as exc:
            stages["http"] = failure(exc)
        finally:
            if secured:
                secured.close()
    return stages


def _validate_web(
    url: str, authorized: bool, timeout: float, max_bytes: int
) -> tuple[WebTarget, Deadline]:
    authorize(authorized)
    target = web_target(url)
    if type(max_bytes) is not int or not 1 <= max_bytes <= 65536:
        raise DiagnosticsError("max_bytes deve estar entre 1 e 65536")
    return target, Deadline(timeout)


def http_check(
    url: str, *, authorized: bool = False, timeout: float = 5, max_bytes: int = 4096
) -> dict[str, Any]:
    """Perform one bounded GET, with verified TLS for HTTPS and no redirect follow."""
    target, deadline = _validate_web(url, authorized, timeout, max_bytes)
    return _web_exchange(target, deadline, max_bytes, connectivity=False)


def web_check(
    url: str, *, authorized: bool = False, timeout: float = 5, max_bytes: int = 4096
) -> dict[str, Any]:
    """Separate DNS, ICMP, TCP, TLS and HTTP evidence in one web diagnosis."""
    target, deadline = _validate_web(url, authorized, timeout, max_bytes)
    stages = _web_exchange(target, deadline, max_bytes, connectivity=True)
    causes = []
    if not stages["dns"]["addresses"]:
        causes.append(
            "Resolução não forneceu IP utilizável; "
            "confira nome e resolvedor autorizado."
        )
    if stages["tcp"]["status"] == "refused":
        causes.append(
            "Conexão recusada: serviço ausente ou rejeição por política "
            "são possibilidades."
        )
    if stages["tcp"]["status"] == "timeout":
        causes.append(
            "Timeout TCP: filtragem, perda ou indisponibilidade do caminho "
            "são possibilidades."
        )
    if stages["tls"]["status"] == "certificate_invalid":
        causes.append(
            "Validação TLS falhou; confira hostname, datas, cadeia e relógio local."
        )
    elif stages["tls"]["status"] in ("handshake_error", "timeout"):
        causes.append(
            "TLS não concluiu; confira protocolo, serviço e tempo disponível."
        )
    if stages["http"]["status"] in ("timeout", "error"):
        causes.append(
            "A troca HTTP não concluiu; "
            "confira o tempo disponível e a resposta do serviço."
        )
    if stages["http"].get("http_status", 0) >= 400:
        causes.append(
            "O servidor respondeu com erro HTTP; o código isolado não comprova a causa."
        )
    if stages["connectivity"]["status"] == "inconclusive":
        causes.append(
            "ICMP sem resposta é inconclusivo; "
            "TCP/TLS/HTTP foram avaliados separadamente."
        )
    return {
        "stages": stages,
        "possible_causes": causes,
        "note": "Resultados descrevem esta amostra e não comprovam uma causa única.",
    }
