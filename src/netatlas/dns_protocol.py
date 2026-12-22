"""Bounded DNS queries using dnspython's established wire parser and transports."""

from __future__ import annotations

import ipaddress
import time
from typing import Any

import dns.exception
import dns.flags
import dns.message
import dns.query
import dns.rcode
import dns.rdatatype
import dns.resolver

from netatlas.interfaces import DiagnosticsError
from netatlas.protocol_support import (
    Deadline,
    authorize,
    failure,
    validate_host,
    validate_port,
)

RECORD_TYPES = ("A", "AAAA", "CNAME", "MX", "TXT")


def nameserver(server: str | None) -> str:
    """Choose one literal resolver, without DNS bootstrap or resolver discovery."""
    if server is None:
        configured = dns.resolver.Resolver().nameservers
        if not configured or not isinstance(configured[0], str):
            raise DiagnosticsError("nenhum servidor DNS IP configurado")
        server = configured[0]
    server = validate_host(server)
    try:
        return str(ipaddress.ip_address(server))
    except ValueError as exc:
        raise DiagnosticsError("servidor DNS deve ser IP literal") from exc


def exchange(
    domain: str,
    record_type: str,
    server: str,
    port: int,
    deadline: Deadline,
    *,
    udp_only: bool = False,
) -> dns.message.Message:
    """Send one DNS query; use one TCP fallback for a truncated UDP response."""
    request = dns.message.make_query(
        domain + ".", record_type, use_edns=0, payload=1232
    )
    try:
        response = dns.query.udp(
            request,
            server,
            port=port,
            timeout=deadline.remaining(),
            raise_on_truncation=not udp_only,
        )
    except dns.message.Truncated:
        response = dns.query.tcp(
            request, server, port=port, timeout=deadline.remaining()
        )
    return response


def _records(
    response: dns.message.Message, record_type: str
) -> tuple[list[dict[str, Any]], bool]:
    records = []
    clipped = False
    for rrset in response.answer:
        if rrset.rdtype != dns.rdatatype.from_text(record_type):
            continue
        for item in rrset:
            if len(records) >= 32:
                clipped = True
                break
            text = item.to_text()
            records.append(
                {"name": str(rrset.name), "ttl": rrset.ttl, "value": text[:4096]}
            )
            clipped |= len(text) > 4096
    return records, clipped


def query_records(
    domain: str,
    record_types: list[str],
    deadline: Deadline,
    server: str | None = None,
    port: int = 53,
) -> dict[str, Any]:
    """Return per-type resolution status, bounded records and query RTT."""
    domain = validate_host(domain)
    validate_port(port)
    if (
        not record_types
        or len(record_types) > 5
        or len(set(record_types)) != len(record_types)
        or any(kind not in RECORD_TYPES for kind in record_types)
    ):
        raise DiagnosticsError(
            "tipos DNS permitidos: A, AAAA, CNAME, MX e TXT, sem repetição"
        )
    reports = {}
    try:
        server = nameserver(server)
    except (DiagnosticsError, dns.exception.DNSException) as exc:
        return {
            "status": "error",
            "domain": domain,
            "queries": {},
            "error": str(exc)[:512],
        }
    for kind in record_types:
        start = time.monotonic()
        try:
            response = exchange(domain, kind, server, port, deadline)
            records, clipped = _records(response, kind)
            code = dns.rcode.to_text(response.rcode())
            status = (
                "ok"
                if code == "NOERROR" and records
                else ("no_data" if code == "NOERROR" else code.lower())
            )
            report = {
                "status": status,
                "rcode": code,
                "records": records,
                "records_limited": clipped,
            }
        except (OSError, dns.exception.DNSException) as exc:
            report = (
                {"status": "timeout"}
                if isinstance(exc, dns.exception.Timeout)
                else failure(exc)
            )
        report["elapsed_ms"] = (time.monotonic() - start) * 1000
        reports[kind] = report
    statuses = {item["status"] for item in reports.values()}
    status = (
        "ok"
        if "ok" in statuses
        else (next(iter(statuses)) if len(statuses) == 1 else "error")
    )
    return {
        "status": status,
        "domain": domain,
        "server": server,
        "port": port,
        "queries": reports,
    }


def dns_check(
    domain: str,
    *,
    authorized: bool = False,
    timeout: float = 5,
    record_types: list[str] | None = None,
    server: str | None = None,
    port: int = 53,
) -> dict[str, Any]:
    """Query selected DNS records with explicit authorization and one time budget."""
    authorize(authorized)
    return query_records(
        domain,
        record_types if record_types is not None else list(RECORD_TYPES),
        Deadline(timeout),
        server,
        port,
    )


def resolve_host(
    host: str, deadline: Deadline, server: str | None = None
) -> dict[str, Any]:
    """Resolve once for a diagnostic and pin subsequent work to returned IPs."""
    host = validate_host(host)
    try:
        literal = str(ipaddress.ip_address(host))
    except ValueError:
        literal = None
    if literal or host == "localhost":
        return {
            "status": "ok",
            "source": "literal" if literal else "localhost",
            "addresses": [literal or "127.0.0.1"],
            "elapsed_ms": 0.0,
        }
    start = time.monotonic()
    report = query_records(host, ["A", "AAAA"], deadline, server)
    addresses = []
    for query in report["queries"].values():
        for record in query.get("records", []):
            try:
                value = validate_host(record["value"])
                ipaddress.ip_address(value)
            except (DiagnosticsError, ValueError):
                continue
            if value not in addresses:
                addresses.append(value)
    report["addresses"] = addresses[:32]
    if not addresses and report["status"] == "ok":
        report["status"] = "no_usable_address"
    report["elapsed_ms"] = (time.monotonic() - start) * 1000
    return report
