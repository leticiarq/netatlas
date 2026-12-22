"""Small local device inventory and optional offline OUI lookup."""

from __future__ import annotations

import csv
import fcntl
import json
import os
import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from netatlas.interfaces import DiagnosticsError

_MAC = re.compile(r"^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$", re.IGNORECASE)


def normalize_mac(value: str | None) -> str | None:
    """Return a canonical unicast MAC address, or None if unusable."""
    if value is None or not _MAC.fullmatch(value):
        return None
    mac = value.lower()
    if int(mac[:2], 16) & 1 or mac == "00:00:00:00:00:00":
        return None
    return mac


def is_local_mac(mac: str) -> bool:
    """Indicate a locally administered, possibly randomized MAC address."""
    return bool(int(mac[:2], 16) & 2)


def load_oui(path: Path | None) -> dict[str, str]:
    """Load a local IEEE-style CSV (Assignment, Organization Name)."""
    if path is None:
        return {}
    try:
        if path.stat().st_size > 10_000_000:
            raise DiagnosticsError("arquivo OUI excede 10 MB")
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if not reader.fieldnames or not (
                {"Assignment", "Organization Name"} <= set(reader.fieldnames)
                or {"oui", "vendor"} <= set(reader.fieldnames)
            ):
                raise DiagnosticsError(
                    "CSV OUI requer Assignment/Organization Name ou oui/vendor"
                )
            result = {}
            for row in reader:
                raw = (row.get("Assignment") or row.get("oui") or "").replace(":", "")
                name = (row.get("Organization Name") or row.get("vendor") or "").strip()
                if re.fullmatch(r"[0-9A-Fa-f]{6}", raw) and name:
                    result[raw.lower()] = name
            return result
    except OSError as exc:
        raise DiagnosticsError(f"não foi possível ler CSV OUI: {exc}") from exc


def manufacturer(mac: str, ouis: dict[str, str]) -> str | None:
    """Return an estimate only for globally administered addresses."""
    if is_local_mac(mac):
        return None
    return ouis.get(mac.replace(":", "")[:6])


def default_state_path() -> Path:
    """Return the per-user inventory file, respecting XDG_STATE_HOME."""
    root = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return root / "netatlas" / "devices.json"


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(
            Path(f"{path}.lock"), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600
        )
        with os.fdopen(descriptor, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield
    except OSError as exc:
        raise DiagnosticsError(f"não foi possível acessar inventário: {exc}") from exc


def _load(path: Path) -> dict[str, Any]:
    if path.is_symlink():
        raise DiagnosticsError("inventário não pode ser um link simbólico")
    if not path.exists():
        return {"devices": [], "last_scans": {}}
    try:
        if path.stat().st_size > 10_000_000:
            raise DiagnosticsError("inventário excede 10 MB")
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("devices"), list):
            raise ValueError("estrutura inválida")
        if not isinstance(data.get("last_scans"), dict):
            raise ValueError("estrutura inválida")
        for device in data["devices"]:
            if not isinstance(device, dict) or not all(
                isinstance(device.get(key), str)
                for key in ("interface", "mac", "first_seen", "last_seen")
            ):
                raise ValueError("dispositivo inválido")
            if not isinstance(device.get("ips"), list) or not all(
                isinstance(ip, str) for ip in device["ips"]
            ):
                raise ValueError("endereços do dispositivo inválidos")
        if not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in data["last_scans"].items()
        ):
            raise ValueError("histórico de varredura inválido")
        return data
    except (OSError, ValueError) as exc:
        raise DiagnosticsError(f"inventário inválido ou inacessível: {exc}") from exc


def _save(path: Path, state: dict[str, Any]) -> None:
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".devices-",
            delete=False,
        ) as output:
            temporary = output.name
            os.chmod(temporary, 0o600)
            json.dump(state, output, ensure_ascii=False, indent=2, sort_keys=True)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        raise DiagnosticsError(f"não foi possível salvar inventário: {exc}") from exc
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def read_devices(path: Path) -> list[dict[str, Any]]:
    """Read previously recorded devices without generating network traffic."""
    with _locked(path):
        return _load(path)["devices"]


def reserve_scan(path: Path, scope: str, now: datetime, cooldown: int = 60) -> None:
    """Enforce a persistent minimum interval between scans of one scope."""
    with _locked(path):
        state = _load(path)
        previous = state["last_scans"].get(scope)
        if previous:
            try:
                elapsed = (now - datetime.fromisoformat(previous)).total_seconds()
            except (ValueError, TypeError) as exc:
                raise DiagnosticsError("registro de varredura inválido") from exc
            if elapsed < cooldown:
                wait = max(1, int(cooldown - elapsed))
                raise DiagnosticsError(f"aguarde {wait} s para repetir a varredura")
        state["last_scans"][scope] = now.astimezone(UTC).isoformat()
        _save(path, state)


def observe(
    path: Path, entries: list[dict[str, str]], now: datetime, ouis: dict[str, str]
) -> dict[str, Any]:
    """Record current IP/MAC observations and report new or changed associations."""
    default_timestamp = now.astimezone(UTC).isoformat()
    with _locked(path):
        state = _load(path)
        devices = state["devices"]
        new_devices = []
        changes = []
        for entry in entries:
            timestamp = entry.get("observed_at", default_timestamp)
            mac = normalize_mac(entry.get("mac"))
            if mac is None:
                continue
            interface, ip = entry["interface"], entry["ip"]
            old = next(
                (
                    item
                    for item in devices
                    if item["interface"] == interface
                    and ip in item["ips"]
                    and item["mac"] != mac
                ),
                None,
            )
            if old:
                old["ips"].remove(ip)
                changes.append(
                    {
                        "type": "ip_mac_changed",
                        "interface": interface,
                        "ip": ip,
                        "old_mac": old["mac"],
                        "new_mac": mac,
                        "at": timestamp,
                    }
                )
            device = next(
                (
                    item
                    for item in devices
                    if item["interface"] == interface and item["mac"] == mac
                ),
                None,
            )
            if device is None:
                if len(devices) >= 1024:
                    raise DiagnosticsError(
                        "inventário atingiu o limite de 1024 dispositivos"
                    )
                device = {
                    "interface": interface,
                    "mac": mac,
                    "ips": [],
                    "first_seen": timestamp,
                    "last_seen": timestamp,
                    "manufacturer": manufacturer(mac, ouis),
                    "locally_administered": is_local_mac(mac),
                }
                devices.append(device)
                new_devices.append({"interface": interface, "mac": mac})
            elif ip not in device["ips"] and old is None:
                changes.append(
                    {
                        "type": "mac_new_ip",
                        "interface": interface,
                        "ip": ip,
                        "old_mac": None,
                        "new_mac": mac,
                        "at": timestamp,
                    }
                )
            if device.get("manufacturer") is None:
                device["manufacturer"] = manufacturer(mac, ouis)
            if ip not in device["ips"]:
                device["ips"].append(ip)
                device["ips"].sort()
            device["last_seen"] = timestamp
        _save(path, state)
        return {
            "devices": devices,
            "new_devices": new_devices,
            "changed_associations": changes,
        }
