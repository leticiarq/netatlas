"""Read Linux routes and run a bounded, authorized UDP traceroute."""

from __future__ import annotations

import math
import re
from typing import Any

from netatlas.addressing import parse_address
from netatlas.interfaces import DiagnosticsError, _ip_json, _run


def routing_table() -> dict[str, Any]:
    """Read all IPv4/IPv6 routing tables without sending network probes."""
    return {
        "ipv4": _ip_json(["ip", "-4", "-j", "route", "show", "table", "all"]),
        "ipv6": _ip_json(["ip", "-6", "-j", "route", "show", "table", "all"]),
    }


def _interface_options(interface: str | None) -> list[str]:
    if interface is None:
        return []
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,14}", interface):
        raise DiagnosticsError("nome de interface inválido")
    return [interface]


def route_for(destination: str, interface: str | None = None) -> dict[str, Any]:
    """Ask the kernel which route it would use for a literal destination IP."""
    address = parse_address(destination)
    options = _interface_options(interface)
    command = ["ip", f"-{address.version}", "-j", "route", "get", str(address)]
    if options:
        command.extend(["oif", *options])
    return {"destination": str(address), "routes": _ip_json(command)}


def parse_trace(output: str) -> list[dict[str, Any]]:
    """Parse Linux traceroute numeric output, preserving individual probe RTTs."""
    hops = []
    for line in output.splitlines():
        match = re.match(r"^\s*(\d+)\s+(.+)$", line)
        if match is None:
            continue
        ttl = int(match[1])
        tokens = match[2].split()
        probes: list[dict[str, Any]] = []
        current_address = None
        index = 0
        while index < len(tokens):
            token = tokens[index]
            if token == "*":
                probes.append({"address": None, "rtt_ms": None, "annotation": None})
            elif token.startswith("!") and probes:
                probes[-1]["annotation"] = token
            elif re.fullmatch(r"\d+(?:\.\d+)?", token) and tokens[
                index + 1 : index + 2
            ] == ["ms"]:
                if current_address is None:
                    raise DiagnosticsError("RTT de traceroute sem endereço de resposta")
                probes.append(
                    {
                        "address": current_address,
                        "rtt_ms": float(token),
                        "annotation": None,
                    }
                )
                index += 1
            else:
                try:
                    current_address = str(parse_address(token))
                except DiagnosticsError as exc:
                    raise DiagnosticsError(
                        f"saída de traceroute não reconhecida: {line.strip()}"
                    ) from exc
            index += 1
        if not probes:
            raise DiagnosticsError("salto de traceroute sem respostas ou marcadores")
        hops.append({"hop": ttl, "probes": probes})
    if not hops:
        raise DiagnosticsError("nenhum salto interpretável na saída de traceroute")
    if [hop["hop"] for hop in hops] != list(range(1, len(hops) + 1)):
        raise DiagnosticsError("sequência de saltos inválida no traceroute")
    return hops


def trace(
    destination: str,
    *,
    authorized: bool = False,
    max_hops: int = 16,
    queries: int = 1,
    timeout: float = 1.0,
    interval: float = 0.2,
    interface: str | None = None,
) -> dict[str, Any]:
    """Trace one literal unicast IP with serialized, rate-limited UDP probes."""
    if not authorized:
        raise DiagnosticsError("traceroute requer autorização explícita")
    address = parse_address(destination)
    if (
        address.is_multicast
        or address.is_unspecified
        or (address.version == 4 and address.is_reserved)
    ):
        raise DiagnosticsError("traceroute requer destino unicast")
    options = _interface_options(interface)
    if address.version == 6 and address.is_link_local and not options:
        raise DiagnosticsError("destino IPv6 link-local requer --interface")
    if type(max_hops) is not int or not 1 <= max_hops <= 32:
        raise DiagnosticsError("max_hops deve estar entre 1 e 32")
    if type(queries) is not int or not 1 <= queries <= 3:
        raise DiagnosticsError("queries deve estar entre 1 e 3")
    if not math.isfinite(timeout) or not 0.5 <= timeout <= 3:
        raise DiagnosticsError("timeout deve estar entre 0.5 e 3 segundos")
    if not math.isfinite(interval) or not 0.2 <= interval <= 2:
        raise DiagnosticsError("interval deve estar entre 0.2 e 2 segundos")
    command = [
        "traceroute",
        f"-{address.version}",
        "-n",
        "-N",
        "1",
        "-m",
        str(max_hops),
        "-q",
        str(queries),
        "-w",
        str(timeout),
        "-z",
        str(interval),
    ]
    if options:
        command.extend(["-i", *options])
    command.extend(["--", str(address)])
    budget = max_hops * queries * (timeout + interval) + 5
    result = _run(command, timeout=budget)
    if result.returncode != 0:
        raise DiagnosticsError(
            f"traceroute falhou: {(result.stderr or result.stdout).strip()}"
        )
    hops = parse_trace(result.stdout)
    if len(hops) > max_hops or any(len(hop["probes"]) != queries for hop in hops):
        raise DiagnosticsError(
            "saída de traceroute incompatível com os limites solicitados"
        )
    return {
        "destination": str(address),
        "method": "UDP",
        "hops": hops,
        "destination_responded": any(
            probe["address"] == str(address) for hop in hops for probe in hop["probes"]
        ),
        "probe_limit": max_hops * queries,
        "process_timeout_seconds": budget,
        "note": (
            "Saltos sem resposta não provam falha; "
            "filtragem e limites ICMP podem ocultá-los."
        ),
    }
