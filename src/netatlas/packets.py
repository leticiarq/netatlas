"""Bounded classic-PCAP analysis and metadata-only capture via tcpdump."""

from __future__ import annotations

import ipaddress
import math
import os
import stat
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, BinaryIO

from netatlas.interfaces import DiagnosticsError, list_interfaces

MAX_PACKETS = 10000
MAX_FILE = 64 * 1024 * 1024
PROTOCOLS = ("Ethernet", "ARP", "IPv4", "IPv6", "ICMP", "TCP", "UDP", "DNS")


def _limits(count: int) -> None:
    if not 1 <= count <= MAX_PACKETS:
        raise DiagnosticsError("quantidade deve estar entre 1 e 10000")


def interpret(data: bytes, timestamp: float, wire_size: int) -> dict[str, Any]:
    """Interpret outer headers only; never return application data or DNS names."""
    result: dict[str, Any] = {
        "timestamp": timestamp,
        "size": wire_size,
        "captured_size": len(data),
        "protocols": [],
        "headers": {},
        "malformed": False,
        "truncated": len(data) < wire_size,
    }
    protocols = result["protocols"]
    headers = result["headers"]

    def need(end: int) -> None:
        if end > len(data):
            raise ValueError("cabeçalho incompleto")

    try:
        need(14)
        result["destination_mac"] = data[:6].hex(":")
        result["source_mac"] = data[6:12].hex(":")
        kind = int.from_bytes(data[12:14])
        protocols.append("Ethernet")
        headers["ethernet"] = {"type": kind}
        offset = 14
        if kind == 0x0806:
            need(offset + 28)
            hardware, proto, hlen, plen, operation = struct.unpack_from(
                "!HHBBH", data, offset
            )
            if (hardware, proto, hlen, plen) != (1, 0x0800, 6, 4):
                raise ValueError("ARP não suportado")
            protocols.append("ARP")
            headers["arp"] = {"operation": operation}
            result["source_ip"] = str(ipaddress.ip_address(data[28:32]))
            result["destination_ip"] = str(ipaddress.ip_address(data[38:42]))
            return result
        if kind == 0x0800:
            need(offset + 20)
            ihl = (data[offset] & 15) * 4
            total = int.from_bytes(data[offset + 2 : offset + 4])
            if data[offset] >> 4 != 4 or ihl < 20 or total < ihl:
                raise ValueError("IPv4 inválido")
            need(offset + ihl)
            data = data[: offset + total]
            protocols.append("IPv4")
            headers["ipv4"] = {
                "header_size": ihl,
                "total_length": total,
                "ttl": data[offset + 8],
            }
            result["source_ip"] = str(
                ipaddress.ip_address(data[offset + 12 : offset + 16])
            )
            result["destination_ip"] = str(
                ipaddress.ip_address(data[offset + 16 : offset + 20])
            )
            transport = data[offset + 9]
            fragment = int.from_bytes(data[offset + 6 : offset + 8])
            headers["ipv4"]["fragment_offset"] = fragment & 8191
            offset += ihl
            if fragment & 8191:
                return result
        elif kind == 0x86DD:
            need(offset + 40)
            if data[offset] >> 4 != 6:
                raise ValueError("IPv6 inválido")
            length = int.from_bytes(data[offset + 4 : offset + 6])
            protocols.append("IPv6")
            headers["ipv6"] = {"payload_length": length, "hop_limit": data[offset + 7]}
            result["source_ip"] = str(
                ipaddress.ip_address(data[offset + 8 : offset + 24])
            )
            result["destination_ip"] = str(
                ipaddress.ip_address(data[offset + 24 : offset + 40])
            )
            transport = data[offset + 6]
            data = data[: offset + 40 + length]
            offset += 40
            # Extension headers are intentionally not interpreted as transport.
        else:
            return result
        if transport in (1, 58):
            need(offset + 4)
            protocols.append("ICMP")
            headers["icmp"] = {"type": data[offset], "code": data[offset + 1]}
        elif transport in (6, 17):
            need(offset + (20 if transport == 6 else 8))
            source, destination = struct.unpack_from("!HH", data, offset)
            result.update(source_port=source, destination_port=destination)
            protocol = "TCP" if transport == 6 else "UDP"
            protocols.append(protocol)
            if transport == 6:
                size = (data[offset + 12] >> 4) * 4
                if size < 20:
                    raise ValueError("TCP inválido")
                need(offset + size)
                flags = ((data[offset + 12] & 1) << 8) | data[offset + 13]
                result["tcp_flags"] = [
                    name
                    for bit, name in enumerate(
                        ("FIN", "SYN", "RST", "PSH", "ACK", "URG", "ECE", "CWR", "NS")
                    )
                    if flags & (1 << bit)
                ]
                headers["tcp"] = {
                    "header_size": size,
                    "sequence": int.from_bytes(data[offset + 4 : offset + 8]),
                    "acknowledgment": int.from_bytes(data[offset + 8 : offset + 12]),
                    "window": int.from_bytes(data[offset + 14 : offset + 16]),
                }
                offset += size
            else:
                length = int.from_bytes(data[offset + 4 : offset + 6])
                if length < 8:
                    raise ValueError("UDP inválido")
                headers["udp"] = {"length": length}
                data = data[: offset + length]
                offset += 8
            if 53 in (source, destination):
                if transport == 6:
                    need(offset + 2)
                    dns_length = int.from_bytes(data[offset : offset + 2])
                    if dns_length < 12:
                        raise ValueError("DNS TCP inválido")
                    offset += 2
                need(offset + 12)
                identifier, flags, questions, answers, _, _ = struct.unpack_from(
                    "!6H", data, offset
                )
                protocols.append("DNS")
                headers["dns"] = {
                    "id": identifier,
                    "response": bool(flags & 0x8000),
                    "rcode": flags & 15,
                    "questions": questions,
                    "answers": answers,
                }
    except (ValueError, struct.error):
        result["malformed"] = True
    return result


def _records(stream: BinaryIO, count: int) -> tuple[list[dict[str, Any]], bool]:
    header = stream.read(24)
    magic = header[:4]
    formats = {
        b"\xd4\xc3\xb2\xa1": ("<", 1e6),
        b"\xa1\xb2\xc3\xd4": (">", 1e6),
        b"\x4d\x3c\xb2\xa1": ("<", 1e9),
        b"\xa1\xb2\x3c\x4d": (">", 1e9),
    }
    if len(header) != 24 or magic not in formats:
        raise DiagnosticsError("PCAP clássico inválido; PCAPNG não suportado")
    endian, resolution = formats[magic]
    major, minor, _, _, snaplen, link = struct.unpack(endian + "HHIIII", header[4:])
    if (major, minor) != (2, 4) or link != 1 or not 1 <= snaplen <= 65535:
        raise DiagnosticsError("PCAP requer versão 2.4, Ethernet e snaplen até 65535")
    packets = []
    consumed = 24
    for _ in range(count):
        record = stream.read(16)
        if not record:
            return packets, False
        if len(record) != 16:
            raise DiagnosticsError("registro PCAP incompleto")
        seconds, fraction, captured, wire = struct.unpack(endian + "IIII", record)
        consumed += 16 + captured
        if (
            captured > snaplen
            or wire < captured
            or fraction >= resolution
            or consumed > MAX_FILE
        ):
            raise DiagnosticsError("tamanho ou timestamp PCAP inválido")
        data = stream.read(captured)
        if len(data) != captured:
            raise DiagnosticsError("pacote PCAP incompleto")
        packets.append(interpret(data, seconds + fraction / resolution, wire))
    return packets, bool(stream.read(1))


def summarize(packets: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate layered protocols and bidirectional endpoint flows."""
    counts: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    flows: dict[tuple, dict[str, Any]] = {}
    for packet in packets:
        for protocol in packet["protocols"]:
            counts[protocol] += 1
            sizes[protocol] += packet["size"]
        if "source_ip" not in packet:
            continue
        endpoints = sorted(
            (
                (packet["source_ip"], packet.get("source_port", 0)),
                (packet["destination_ip"], packet.get("destination_port", 0)),
            )
        )
        transport = next(
            (p for p in ("TCP", "UDP", "ICMP", "ARP") if p in packet["protocols"]),
            packet["protocols"][-1],
        )
        key = (transport, *endpoints)
        flow = flows.setdefault(
            key,
            {"protocol": transport, "endpoints": endpoints, "packets": 0, "bytes": 0},
        )
        flow["packets"] += 1
        flow["bytes"] += packet["size"]
    timestamps = [p["timestamp"] for p in packets]
    duration = max(timestamps) - min(timestamps) if timestamps else 0
    total = sum(p["size"] for p in packets)
    return {
        "packets": len(packets),
        "bytes": total,
        "duration_seconds": duration,
        "bits_per_second": total * 8 / duration if duration else None,
        "malformed": sum(p["malformed"] for p in packets),
        "protocols": {p: {"packets": counts[p], "bytes": sizes[p]} for p in counts},
        "flows": list(flows.values()),
    }


def analyze(
    path: Path,
    *,
    count: int = 1000,
    protocol: str | None = None,
    host: str | None = None,
    port: int | None = None,
) -> dict[str, Any]:
    """Validate and analyze a bounded prefix of a classic Ethernet PCAP."""
    _limits(count)
    if protocol is not None and protocol not in PROTOCOLS:
        raise DiagnosticsError("protocolo desconhecido")
    if host is not None:
        try:
            host = str(ipaddress.ip_address(host))
        except ValueError as exc:
            raise DiagnosticsError("filtro host requer IP literal") from exc
    if port is not None and not 0 <= port <= 65535:
        raise DiagnosticsError("porta deve estar entre 0 e 65535")
    try:
        # Nonblocking open prevents a FIFO from blocking before fstat validation.
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise DiagnosticsError("PCAP requer arquivo regular")
            if info.st_size > MAX_FILE:
                raise DiagnosticsError("PCAP excede 64 MiB")
            packets, limited = _records(stream, count)
    except OSError as exc:
        raise DiagnosticsError(f"não foi possível ler PCAP: {exc}") from exc
    examined = len(packets)
    packets = [
        p
        for p in packets
        if (protocol is None or protocol in p["protocols"])
        and (host is None or host in (p.get("source_ip"), p.get("destination_ip")))
        and (port is None or port in (p.get("source_port"), p.get("destination_port")))
    ]
    return {
        "examined": examined,
        "limited": limited,
        "packets": packets,
        "statistics": summarize(packets),
    }


def capture(
    interface: str, *, authorized: bool = False, duration: float = 5, count: int = 1000
) -> dict[str, Any]:
    """Run a separately privileged tcpdump; retain only sanitized metadata.

    A private anonymous temporary file contains bounded raw headers briefly and
    is deleted on close. No PCAP is exported. Snaplen 54 avoids application
    payload for ordinary Ethernet IPv4/TCP, but cannot guarantee this for all
    protocols; restrict capture to TCP SYN without data using a kernel filter.
    """
    _limits(count)
    if not authorized:
        raise DiagnosticsError("captura requer autorização explícita")
    if not math.isfinite(duration) or not 0.1 <= duration <= 60:
        raise DiagnosticsError("duração deve estar entre 0.1 e 60 segundos")
    if interface not in [i["name"] for i in list_interfaces()]:
        raise DiagnosticsError("interface indisponível")
    if os.geteuid() == 0:
        raise DiagnosticsError("não execute a aplicação como root; configure o helper")
    # Fixed filter: IPv4, no options/fragments, SYN, exactly a TCP header.
    expression = (
        "ip and tcp and (ip[0] = 0x45) and (ip[6:2] & 0x3fff = 0) "
        "and (tcp[13] & 2 != 0) and (tcp[12] & 0xf0 = 0x50) "
        "and (ip[2:2] = 40)"
    )
    command = [
        "tcpdump",
        "-i",
        interface,
        "-p",
        "-n",
        "-U",
        "-s",
        "54",
        "-c",
        str(count),
        "-w",
        "-",
        expression,
    ]
    try:
        with tempfile.TemporaryFile() as output:
            process = subprocess.Popen(
                command, stdout=output, stderr=subprocess.DEVNULL
            )
            try:
                process.wait(timeout=duration)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
            if process.returncode not in (0, -15):
                raise DiagnosticsError(
                    "tcpdump falhou; confira instalação e permissões do helper"
                )
            output.seek(0)
            packets, limited = _records(output, count)
    except OSError as exc:
        raise DiagnosticsError(f"helper de captura indisponível: {exc}") from exc
    return {
        "interface": interface,
        "scope": "IPv4 TCP SYN sem payload, cabeçalhos fixos",
        "limited": limited,
        "packets": packets,
        "statistics": summarize(packets),
    }
