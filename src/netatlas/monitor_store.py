"""Private, bounded, atomically replaced monitoring history (Linux)."""

from __future__ import annotations

import fcntl
import ipaddress
import json
import os
import stat
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from netatlas.interfaces import DiagnosticsError
from netatlas.inventory import normalize_mac
from netatlas.monitor_config import MonitorConfig, number, parse_config

MAX_STATE_BYTES = 16 * 1024 * 1024


def timestamp(value: str) -> datetime:
    """Require an aware ISO timestamp and normalize it to UTC."""
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError("UTC obrigatório")
        return parsed.astimezone(UTC)
    except (ValueError, TypeError, AttributeError) as exc:
        raise DiagnosticsError("timestamp de monitoramento inválido") from exc


def read_json(path: Path, limit: int, *, private: bool = False) -> Any:
    """Read bounded regular files without following symlinks or blocking on FIFOs."""

    def constant(value: str) -> None:
        raise ValueError("número não finito")

    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise DiagnosticsError("JSON requer arquivo regular dentro do limite")
            if private and (info.st_uid != os.getuid() or info.st_mode & 0o077):
                raise DiagnosticsError("histórico requer dono atual e permissões 0600")
            data = source.read(limit + 1)
            if len(data) > limit:
                raise DiagnosticsError("JSON excede limite de bytes")
            return json.loads(data, parse_constant=constant)
    except FileNotFoundError:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise DiagnosticsError(f"JSON inválido ou inacessível: {path.name}") from exc


def load_config(path: Path) -> MonitorConfig:
    """Load a configuration limited to 64 KiB; unknown keys are rejected."""
    try:
        return parse_config(read_json(path, 65536))
    except FileNotFoundError as exc:
        raise DiagnosticsError("arquivo de configuração não encontrado") from exc


def default_history_path() -> Path:
    """Use a per-user state directory, independent of the M02 inventory."""
    root = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return root / "netatlas" / "monitor.json"


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Permit one monitor per history, failing promptly rather than overlapping."""
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(
            str(path) + ".lock",
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK,
            0o600,
        )
        with os.fdopen(descriptor, "w") as lock:
            info = os.fstat(lock.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077
            ):
                raise DiagnosticsError("lock requer arquivo privado do usuário atual")
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise DiagnosticsError(
                    "monitoramento já está em execução neste histórico"
                ) from exc
            yield
    except OSError as exc:
        raise DiagnosticsError(
            "não foi possível acessar histórico de monitoramento"
        ) from exc


def _validate_sample(sample: dict[str, Any], config: MonitorConfig) -> None:
    if set(sample) != {
        "at",
        "targets",
        "interfaces",
        "neighbors",
        "wireless",
        "limitations",
    }:
        raise ValueError("amostra inválida")
    if not isinstance(sample["targets"], list) or len(sample["targets"]) != len(
        config.targets
    ):
        raise ValueError("destinos inválidos")
    for entry, target in zip(sample["targets"], config.targets, strict=True):
        if (
            not isinstance(entry, dict)
            or set(entry) != {"host", "icmp", "services"}
            or entry["host"] != target.host
        ):
            raise ValueError("destino inválido")
        ping = entry["icmp"]
        if target.icmp:
            if not isinstance(ping, dict) or ping.get("status") not in (
                "replied",
                "no_reply",
                "measurement_error",
            ):
                raise ValueError("ICMP inválido")
            if ping["status"] != "measurement_error":
                if set(ping) != {
                    "status",
                    "sent",
                    "received",
                    "packet_loss_percent",
                    "rtt_avg_ms",
                    "rtt_min_ms",
                    "rtt_max_ms",
                }:
                    raise ValueError("campos ICMP inválidos")
                if (
                    type(ping["sent"]) is not int
                    or ping["sent"] != 3
                    or type(ping["received"]) is not int
                ):
                    raise ValueError("contagem ICMP inválida")
                number(ping["received"], "received", 0, 3)
                number(ping["packet_loss_percent"], "packet_loss_percent", 0, 100)
                for key in ("rtt_avg_ms", "rtt_min_ms", "rtt_max_ms"):
                    if ping[key] is not None:
                        number(ping[key], key, 0, 1e9)
        elif ping is not None:
            raise ValueError("ICMP fora do escopo")
        services = entry["services"]
        if not isinstance(services, list) or len(services) != len(target.services):
            raise ValueError("serviços inválidos")
        for item, service in zip(services, target.services, strict=True):
            if not isinstance(item, dict) or set(item) - {
                "protocol",
                "port",
                "status",
                "connect_ms",
                "elapsed_ms",
                "version",
                "not_after",
                "expires_in_days",
                "verify_code",
            }:
                raise ValueError("campos de serviço inválidos")
            if (item["protocol"], item["port"]) != (service.protocol, service.port):
                raise ValueError("serviço fora do escopo")
            if item["status"] not in {
                "connected",
                "verified",
                "confirmed",
                "inconclusive",
                "refused",
                "certificate_invalid",
                "handshake_error",
                "dns_error",
                "timeout",
                "error",
                "measurement_error",
            }:
                raise ValueError("estado de serviço inválido")
            for key in ("connect_ms", "elapsed_ms", "expires_in_days", "verify_code"):
                if key in item:
                    number(item[key], key, -1e9 if key == "expires_in_days" else 0, 1e9)
            if "version" in item and item["version"] not in (
                "TLSv1",
                "TLSv1.1",
                "TLSv1.2",
                "TLSv1.3",
            ):
                raise ValueError("versão TLS inválida")
            if "not_after" in item:
                timestamp(item["not_after"])
    for key, limit in (
        ("interfaces", 8),
        ("wireless", 8),
        ("neighbors", 256),
        ("limitations", 512),
    ):
        if not isinstance(sample[key], list) or len(sample[key]) > limit:
            raise ValueError("amostra excede limites")
    for item in sample["interfaces"]:
        if (
            not isinstance(item, dict)
            or set(item)
            != {
                "interface",
                "status",
                "state",
                "link_speed_mbps",
                "rx_bits_per_second",
                "tx_bits_per_second",
                "utilization_percent",
            }
            or item["interface"] not in config.interfaces
            or item["status"] not in ("available", "unavailable")
        ):
            raise ValueError("interface inválida")
        for key in (
            "rx_bits_per_second",
            "tx_bits_per_second",
            "link_speed_mbps",
            "utilization_percent",
        ):
            if item[key] is not None:
                number(item[key], key, 0, 1e18)
    for item in sample["neighbors"]:
        if (
            not isinstance(item, dict)
            or item["interface"] not in config.interfaces
            or normalize_mac(item["mac"]) is None
        ):
            raise ValueError("vizinho inválido")
        ipaddress.ip_address(item["ip"])
    for item in sample["wireless"]:
        if not isinstance(item, dict) or set(item) - {
            "interface",
            "status",
            "connection",
            "signal_dbm",
            "frequency_mhz",
            "channel",
            "nominal_tx_mbps",
            "security",
            "security_status",
        }:
            raise ValueError("campos Wi-Fi inválidos")
        if item["interface"] not in config.interfaces:
            raise ValueError("Wi-Fi fora do escopo")
        security = item.get("security", {})
        if not isinstance(security, dict) or set(security) - {
            "key_mgmt",
            "pairwise_cipher",
            "group_cipher",
            "wpa_state",
            "pmf",
        }:
            raise ValueError("campos de segurança Wi-Fi inválidos")
        if any(
            not isinstance(value, str) or len(value) > 64 for value in security.values()
        ):
            raise ValueError("segurança Wi-Fi inválida")
    if any(
        not isinstance(note, str) or len(note) > 512 for note in sample["limitations"]
    ):
        raise ValueError("limitação inválida")


def load_state(path: Path) -> dict[str, Any] | None:
    """Validate persisted control state before it can affect a new monitoring run."""
    try:
        state = read_json(path, MAX_STATE_BYTES, private=True)
    except FileNotFoundError:
        return None
    try:
        if (
            not isinstance(state, dict)
            or set(state)
            != {
                "version",
                "config",
                "samples",
                "events",
                "devices",
                "alerts",
                "next_run_at",
            }
            or state["version"] != 1
        ):
            raise ValueError("estrutura inválida")
        config = parse_config(state["config"])
        for key, limit in (("samples", 10000), ("events", 10000), ("devices", 1024)):
            values = state[key]
            if not isinstance(values, list) or len(values) > limit:
                raise ValueError("lista inválida")
            for item in values:
                if not isinstance(item, dict):
                    raise ValueError("registro inválido")
                timestamp(item["at"] if key != "devices" else item["last_seen"])
        for sample in state["samples"]:
            _validate_sample(sample, config)
        for event in state["events"]:
            if event["kind"] not in (
                "new_device",
                "mac_new_ip",
                "ip_mac_changed",
                "alert_opened",
                "alert_recovered",
            ) or not isinstance(event["subject"], str):
                raise ValueError("evento inválido")
        if not isinstance(state["alerts"], dict) or len(state["alerts"]) > 512:
            raise ValueError("alertas inválidos")
        for item in state["alerts"].values():
            if not isinstance(item, dict) or type(item["active"]) is not bool:
                raise ValueError("alerta inválido")
            if any(
                type(item[k]) is not int or not 0 <= item[k] <= 10
                for k in ("bad", "good")
            ):
                raise ValueError("confirmação inválida")
            if not all(isinstance(item[k], str) for k in ("kind", "subject")):
                raise ValueError("alerta inválido")
            if item["kind"] not in {
                "icmp_no_reply",
                "latency",
                "loss",
                "utilization",
                "service",
                "certificate",
                "expiry",
                "policy",
                "measurement",
            }:
                raise ValueError("condição inválida")
            timestamp(item["last_seen"])
        for device in state["devices"]:
            if (
                device["interface"] not in config.interfaces
                or normalize_mac(device["mac"]) is None
            ):
                raise ValueError("dispositivo fora do escopo")
            if not all(
                isinstance(device[k], str) for k in ("interface", "mac", "first_seen")
            ):
                raise ValueError("dispositivo inválido")
            if (
                not isinstance(device["ips"], list)
                or len(device["ips"]) > 16
                or not all(isinstance(ip, str) for ip in device["ips"])
            ):
                raise ValueError("IPs inválidos")
            timestamp(device["first_seen"])
            for ip in device["ips"]:
                ipaddress.ip_address(ip)
        if state["next_run_at"] is not None:
            timestamp(state["next_run_at"])
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise DiagnosticsError("histórico de monitoramento inválido") from exc
    return state


def retain(state: dict[str, Any], config: MonitorConfig, now: datetime) -> None:
    """Prune samples, events, baselines and alert state by age and hard counts."""
    cutoff = now - timedelta(days=config.retention_days)
    for key, limit, field in (
        ("samples", config.max_samples, "at"),
        ("events", min(10000, config.max_samples * 4), "at"),
        ("devices", 1024, "last_seen"),
    ):
        state[key] = [item for item in state[key] if timestamp(item[field]) >= cutoff][
            -limit:
        ]
    state["alerts"] = {
        key: item
        for key, item in state["alerts"].items()
        if timestamp(item["last_seen"]) >= cutoff
    }


def save_state(path: Path, state: dict[str, Any]) -> None:
    """Atomically commit a private snapshot, trimming oldest rows to fit 16 MiB."""

    def encode() -> bytes:
        return json.dumps(
            state, ensure_ascii=True, separators=(",", ":"), allow_nan=False
        ).encode()

    data = encode()
    while len(data) > MAX_STATE_BYTES and (state["samples"] or state["events"]):
        for key in ("samples", "events"):
            state[key] = state[key][max(1, len(state[key]) // 2) :]
        data = encode()
    if len(data) > MAX_STATE_BYTES:
        raise DiagnosticsError("metadados de monitoramento excedem 16 MiB")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=".monitor-", delete=False
        ) as output:
            temporary = output.name
            os.fchmod(output.fileno(), 0o600)
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        raise DiagnosticsError("não foi possível salvar histórico") from exc
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
