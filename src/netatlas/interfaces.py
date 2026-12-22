"""Read local Linux interface and routing information without sending traffic."""

from __future__ import annotations

import json
import os
import subprocess
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path
from typing import Any


class DiagnosticsError(Exception):
    """An unavailable tool or invalid diagnostic result."""


def _run(command: list[str], timeout: float = 5) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env={**os.environ, "LC_ALL": "C"},
        )
    except FileNotFoundError as exc:
        raise DiagnosticsError(f"ferramenta indisponível: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DiagnosticsError(f"tempo esgotado: {command[0]}") from exc
    except OSError as exc:
        raise DiagnosticsError(
            f"não foi possível executar {command[0]}: {exc}"
        ) from exc


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None


def _number(path: Path) -> int | None:
    value = _read(path)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def _ip_json(command: list[str]) -> list[dict[str, Any]]:
    result = _run(command)
    if result.returncode != 0:
        raise DiagnosticsError(f"{' '.join(command)} falhou: {result.stderr.strip()}")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise DiagnosticsError("resposta JSON inválida do ip") from exc
    if not isinstance(data, list):
        raise DiagnosticsError("resposta inesperada do ip")
    return data


def list_interfaces(sysfs: Path = Path("/sys/class/net")) -> list[dict[str, Any]]:
    """Return local interfaces, using ip for addresses and sysfs for counters."""
    if not sysfs.is_dir():
        raise DiagnosticsError("interfaces Linux indisponíveis em /sys/class/net")
    try:
        addresses = {
            item.get("ifname"): item
            for item in _ip_json(["ip", "-j", "address", "show"])
        }
        address_status = "available"
    except DiagnosticsError:
        addresses = {}
        address_status = "unavailable"
    interfaces = []
    for entry in sorted(sysfs.iterdir()):
        if not entry.is_dir():
            continue
        details = addresses.get(entry.name, {})
        entries = details.get("addr_info", [])
        ipv4 = []
        ipv6 = []
        for address in entries:
            if address.get("family") == "inet":
                ipv4.append(
                    {
                        "address": address.get("local"),
                        "prefix": address.get("prefixlen"),
                    }
                )
            elif address.get("family") == "inet6":
                ipv6.append(
                    {
                        "address": address.get("local"),
                        "prefix": address.get("prefixlen"),
                    }
                )
        device = entry.resolve()
        kind = "virtual" if "/virtual/" in str(device) else "physical"
        speed = _number(entry / "speed")
        interfaces.append(
            {
                "name": entry.name,
                "address_status": address_status,
                "kind": kind,
                "ipv4": ipv4,
                "ipv6": ipv6,
                "mac": _read(entry / "address"),
                "mtu": _number(entry / "mtu"),
                "state": _read(entry / "operstate"),
                "link_speed_mbps": speed if speed is not None and speed > 0 else None,
                "rx_errors": _number(entry / "statistics" / "rx_errors"),
                "tx_errors": _number(entry / "statistics" / "tx_errors"),
                "rx_bytes": _number(entry / "statistics" / "rx_bytes"),
                "tx_bytes": _number(entry / "statistics" / "tx_bytes"),
            }
        )
    return interfaces


def _proc_routes(proc: Path) -> list[dict[str, Any]]:
    routes: list[dict[str, Any]] = []
    ipv4 = _read(proc / "route")
    if ipv4 is not None:
        for line in ipv4.splitlines()[1:]:
            fields = line.split()
            if len(fields) < 8 or fields[1] != "00000000":
                continue
            try:
                gateway = IPv4Address(bytes.fromhex(fields[2])[::-1])
                routes.append(
                    {
                        "family": "ipv4",
                        "gateway": str(gateway) if int(gateway) else None,
                        "interface": fields[0],
                        "metric": int(fields[6]),
                    }
                )
            except (ValueError, IndexError):
                continue
    ipv6 = _read(proc / "ipv6_route")
    if ipv6 is not None:
        for line in ipv6.splitlines():
            fields = line.split()
            if len(fields) < 10 or fields[0] != "0" * 32 or fields[1] != "00":
                continue
            try:
                gateway = IPv6Address(fields[4])
                routes.append(
                    {
                        "family": "ipv6",
                        "gateway": str(gateway) if int(gateway) else None,
                        "interface": fields[9],
                        "metric": int(fields[5], 16),
                    }
                )
            except (ValueError, IndexError):
                continue
    return routes


def default_gateway(proc: Path = Path("/proc/net")) -> list[dict[str, Any]]:
    """Return default routes for IPv4 and IPv6, including on-link routes."""
    try:
        routes = []
        for family in ("-4", "-6"):
            for route in _ip_json(["ip", family, "-j", "route", "show", "default"]):
                if route.get("dst") != "default":
                    continue
                routes.append(
                    {
                        "family": "ipv4" if family == "-4" else "ipv6",
                        "gateway": route.get("gateway"),
                        "interface": route.get("dev"),
                        "metric": route.get("metric"),
                    }
                )
        return routes
    except DiagnosticsError:
        if not (proc / "route").exists() and not (proc / "ipv6_route").exists():
            raise DiagnosticsError(
                "rotas padrão indisponíveis via ip e /proc"
            ) from None
        return _proc_routes(proc)
