"""Bounded local-link ARP/NDP discovery and passive neighbor inspection."""

from __future__ import annotations

import ipaddress
import re
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from netatlas.interfaces import DiagnosticsError, _ip_json, _run, list_interfaces
from netatlas.inventory import (
    default_state_path,
    load_oui,
    normalize_mac,
    observe,
    read_devices,
    reserve_scan,
)

_INTERFACE = re.compile(r"^[A-Za-z0-9_.-]{1,15}$")
_ARP_REPLY = re.compile(
    r"\breply from ([0-9.]+) \[((?:[0-9a-f]{2}:){5}[0-9a-f]{2})\]",
    re.IGNORECASE,
)


def _validate_interface(name: str) -> None:
    if not _INTERFACE.fullmatch(name) or name.startswith("-"):
        raise DiagnosticsError("nome de interface inválido")


def _proc_arp(path: Path, interface: str | None) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="ascii").splitlines()[1:]
    except OSError as exc:
        raise DiagnosticsError(f"tabela de vizinhos indisponível: {exc}") from exc
    result = []
    for line in lines:
        fields = line.split()
        if len(fields) < 6 or (interface and fields[5] != interface):
            continue
        try:
            ip = str(ipaddress.IPv4Address(fields[0]))
            if not int(fields[2], 16) & 2:
                continue
        except ValueError:
            continue
        result.append(
            {
                "ip": ip,
                "mac": normalize_mac(fields[3]),
                "interface": fields[5],
                "state": "UNKNOWN",
                "source": "proc_arp",
            }
        )
    return result


def neighbors(
    interface: str | None = None, proc_arp: Path = Path("/proc/net/arp")
) -> list[dict[str, Any]]:
    """Read the kernel neighbor cache without generating network traffic."""
    if interface is not None:
        _validate_interface(interface)
    command = ["ip", "-j", "neigh", "show"]
    if interface:
        command.extend(["dev", interface])
    result = []
    try:
        raw = _ip_json(command)
    except DiagnosticsError:
        return _proc_arp(proc_arp, interface)
    for entry in raw:
        try:
            ip = str(ipaddress.ip_address(entry["dst"].split("%")[0]))
        except (KeyError, ValueError, AttributeError):
            continue
        mac = normalize_mac(entry.get("lladdr"))
        state = entry.get("state")
        if isinstance(state, list):
            state = ",".join(state)
        result.append(
            {
                "ip": ip,
                "mac": mac,
                "interface": entry.get("dev"),
                "state": state,
                "source": "neighbor_cache",
            }
        )
    return result


def devices(
    *,
    interface: str | None = None,
    cached: bool = False,
    state_path: Path | None = None,
    oui_file: Path | None = None,
) -> dict[str, Any]:
    """Show inventory and optionally refresh it from reachable cache entries."""
    path = state_path or default_state_path()
    if cached:
        if interface is not None:
            _validate_interface(interface)
        stored = read_devices(path)
        if interface:
            stored = [item for item in stored if item["interface"] == interface]
        return {
            "devices": stored,
            "neighbor_entries": [],
            "new_devices": [],
            "changed_associations": [],
        }
    entries = neighbors(interface)
    reachable = [
        {
            "ip": item["ip"],
            "mac": item["mac"],
            "interface": item["interface"],
            "observed_at": datetime.now(UTC).isoformat(),
        }
        for item in entries
        if item["mac"] and item["interface"] and item["state"] == "REACHABLE"
    ]
    report = observe(path, reachable, datetime.now(UTC), load_oui(oui_file))
    report["neighbor_entries"] = entries
    return report


def _scan_targets(
    network: str, interface: str
) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, list[str]]:
    _validate_interface(interface)
    try:
        scope = ipaddress.ip_network(network, strict=True)
    except ValueError as exc:
        raise DiagnosticsError(f"rede CIDR inválida: {exc}") from exc
    if scope.is_multicast or scope.is_loopback or scope.network_address.is_unspecified:
        raise DiagnosticsError("rede de varredura deve ser unicast e local")
    limit = 32 if scope.version == 4 else 16
    if scope.num_addresses > limit:
        raise DiagnosticsError(f"escopo excede {limit} endereços")
    selected = next(
        (item for item in list_interfaces() if item["name"] == interface), None
    )
    if (
        selected is None
        or selected["state"] != "up"
        or selected["address_status"] != "available"
    ):
        raise DiagnosticsError(
            "interface local ativa com endereços disponíveis é necessária"
        )
    family = "ipv4" if scope.version == 4 else "ipv6"
    locals_ = selected[family]
    matched = []
    for item in locals_:
        try:
            address = ipaddress.ip_interface(f"{item['address']}/{item['prefix']}")
        except ValueError:
            continue
        if scope.subnet_of(address.network):
            matched.append(str(address.ip))
    if not matched:
        raise DiagnosticsError("rede não pertence ao enlace configurado na interface")
    targets = [str(address) for address in scope.hosts() if str(address) not in matched]
    if not targets:
        raise DiagnosticsError("escopo não contém destino externo à interface")
    return scope, targets


def _probe(ip: str, interface: str, timeout: int) -> str | None:
    if ipaddress.ip_address(ip).version == 4:
        command = ["arping", "-f", "-c", "1", "-w", str(timeout), "-I", interface, ip]
        result = _run(command, timeout=timeout + 2)
        if result.returncode == 1 and not result.stderr.strip():
            return None
        if result.returncode != 0:
            raise DiagnosticsError(
                f"arping falhou: {(result.stderr or result.stdout).strip()}"
            )
        for address, mac in _ARP_REPLY.findall(result.stdout):
            if address == ip:
                return normalize_mac(mac)
        raise DiagnosticsError("resposta ARP sem IP/MAC verificável")
    command = [
        "ndisc6",
        "-n",
        "-1",
        "-q",
        "-r",
        "1",
        "-w",
        str(timeout * 1000),
        ip,
        interface,
    ]
    result = _run(command, timeout=timeout + 2)
    if result.returncode == 2:
        return None
    if result.returncode != 0:
        raise DiagnosticsError(
            f"ndisc6 falhou: {(result.stderr or result.stdout).strip()}"
        )
    mac = normalize_mac(result.stdout.strip())
    if mac is None:
        raise DiagnosticsError("resposta NDP sem MAC verificável")
    return mac


def scan(
    network: str,
    interface: str,
    *,
    authorized: bool = False,
    interval: float = 0.2,
    timeout: int = 1,
    state_path: Path | None = None,
    oui_file: Path | None = None,
) -> dict[str, Any]:
    """Probe a small, explicitly authorized on-link IPv4 or IPv6 subnet."""
    if not authorized:
        raise DiagnosticsError("varredura requer autorização explícita")
    if not 0.2 <= interval <= 5:
        raise DiagnosticsError("interval deve estar entre 0.2 e 5 segundos")
    if not 1 <= timeout <= 3:
        raise DiagnosticsError("timeout deve estar entre 1 e 3 segundos")
    scope, targets = _scan_targets(network, interface)
    tool = "arping" if scope.version == 4 else "ndisc6"
    if shutil.which(tool) is None:
        raise DiagnosticsError(f"ferramenta indisponível: {tool}")
    ouis = load_oui(oui_file)
    path = state_path or default_state_path()
    reserve_scan(path, interface, datetime.now(UTC))
    found = []
    for index, ip in enumerate(targets):
        if index:
            time.sleep(interval)
        mac = _probe(ip, interface, timeout)
        if mac:
            found.append(
                {
                    "ip": ip,
                    "mac": mac,
                    "interface": interface,
                    "observed_at": datetime.now(UTC).isoformat(),
                }
            )
    report = observe(path, found, datetime.now(UTC), ouis)
    report.update(
        {
            "network": str(scope),
            "interface": interface,
            "protocol": "ARP" if scope.version == 4 else "NDP",
            "probed": len(targets),
            "responded": len(found),
            "observations": found,
            "note": (
                "Ausência de resposta não prova ausência do dispositivo; "
                "inventário é parcial."
            ),
        }
    )
    return report
