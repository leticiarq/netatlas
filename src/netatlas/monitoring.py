"""Serial periodic monitoring, basic policy audit and evidence-based reports."""

from __future__ import annotations

import ipaddress
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from statistics import mean, median
from threading import Event
from typing import Any

from netatlas import diagnostics, discovery, protocols
from netatlas.interfaces import DiagnosticsError, list_interfaces
from netatlas.inventory import normalize_mac
from netatlas.monitor_config import MonitorConfig, Target, integer, parse_config
from netatlas.monitor_store import (
    default_history_path,
    load_state,
    locked,
    retain,
    save_state,
    timestamp,
)
from netatlas.protocol_support import authorize
from netatlas.wireless import wireless_status

LIMITATIONS = [
    "Amostras discretas não comprovam disponibilidade contínua nem causa de falha.",
    "Silêncio ICMP pode decorrer de filtragem; silêncio UDP é inconclusivo.",
    "Taxas incluem todo o tráfego local; velocidade nominal não é throughput útil.",
    "Vizinhos REACHABLE formam um inventário parcial. "
    "DHCP e MAC aleatório explicam mudanças legítimas.",
    "Não há varredura de portas, captura de payload ou detecção de ataques.",
    "DNS e TLS seguem as limitações M04; datas dependem do relógio local. "
    "Não se garante revogação online.",
    "Retenção reduz o histórico; percentuais representam as amostras retidas.",
]
PROBLEMS = {
    "icmp_no_reply": "ICMP sem resposta; conferir filtragem e conectividade.",
    "latency": "RTT acima do limite ou da mediana recente; conferir filas e carga.",
    "loss": "Perda ICMP acima do limite; não comprova perda de tráfego de aplicação.",
    "utilization": "Taxa observada elevada em relação à capacidade nominal informada.",
    "service": "Serviço não corresponde ao estado esperado nas amostras conclusivas.",
    "certificate": "Certificado TLS inválido; conferir cadeia, nome, datas e relógio.",
    "expiry": "Certificado TLS validado próximo da expiração configurada.",
    "policy": "Verificação TLS não satisfaz a política; conferir protocolo e versão.",
    "measurement": "Medição inconclusiva; conferir ferramentas e permissões.",
}


def _now() -> datetime:
    return datetime.now(UTC)


def _check_stop(stop: Event) -> None:
    if stop.is_set():
        raise InterruptedError("monitoramento interrompido")


def _safe(call, limitations: list[str], label: str) -> dict[str, Any]:
    try:
        return call()
    except (DiagnosticsError, OSError):
        limitations.append(f"{label}: medição indisponível")
        return {"status": "measurement_error"}


def _collect_target(
    target: Target, config: MonitorConfig, stop: Event, limitations: list[str]
) -> dict[str, Any]:
    _check_stop(stop)
    entry: dict[str, Any] = {"host": target.host, "icmp": None, "services": []}
    if target.icmp:
        result = _safe(
            partial(diagnostics.ping, target.host, count=3, interval=0.2, timeout=1),
            limitations,
            f"ICMP {target.host}",
        )
        if "received" in result:
            entry["icmp"] = {
                k: result[k]
                for k in (
                    "sent",
                    "received",
                    "packet_loss_percent",
                    "rtt_avg_ms",
                    "rtt_min_ms",
                    "rtt_max_ms",
                )
            }
            entry["icmp"]["status"] = "replied" if result["received"] else "no_reply"
        else:
            entry["icmp"] = {"status": "measurement_error"}
    for service in target.services:
        _check_stop(stop)
        options = {"authorized": True, "timeout": config.timeout_seconds}
        if service.protocol == "tls":
            result = _safe(
                partial(protocols.tls_check, target.host, port=service.port, **options),
                limitations,
                "TLS",
            )
        elif service.protocol == "udp_dns":
            result = _safe(
                partial(
                    protocols.udp_check,
                    target.host,
                    service.port,
                    protocol="dns",
                    **options,
                ),
                limitations,
                "UDP DNS",
            )
        else:
            result = _safe(
                partial(protocols.tcp_check, target.host, service.port, **options),
                limitations,
                "TCP",
            )
        # Persist metrics, not remote text, DNS records or certificate identities.
        observation = {
            key: result[key]
            for key in (
                "status",
                "connect_ms",
                "elapsed_ms",
                "version",
                "not_after",
                "expires_in_days",
                "verify_code",
            )
            if key in result
        }
        observation.update(protocol=service.protocol, port=service.port)
        entry["services"].append(observation)
    return entry


def _collect_interfaces(
    config: MonitorConfig, stop: Event, limitations: list[str]
) -> list[dict[str, Any]]:
    records = []
    _check_stop(stop)
    try:
        interfaces = {
            i["name"]: i for i in list_interfaces() if i["name"] in config.interfaces
        }
        rates = {
            r["interface"]: r
            for r in diagnostics.observed_rates(duration=0.2)
            if r["interface"] in config.interfaces
        }
    except (DiagnosticsError, OSError):
        interfaces, rates = {}, {}
        limitations.append("Interfaces: medição indisponível")
    for name in config.interfaces:
        info, rate = interfaces.get(name, {}), rates.get(name, {})
        speed = info.get("link_speed_mbps")
        rx, tx = rate.get("rx_bits_per_second"), rate.get("tx_bits_per_second")
        utilization = (
            100 * max(rx, tx) / (speed * 1e6)
            if speed and rx is not None and tx is not None
            else None
        )
        records.append(
            {
                "interface": name,
                "state": info.get("state"),
                "status": "available" if rate else "unavailable",
                "link_speed_mbps": speed,
                "rx_bits_per_second": rx,
                "tx_bits_per_second": tx,
                "utilization_percent": utilization,
            }
        )
        if not rate or not speed:
            limitations.append(f"{name}: taxa ou capacidade nominal indisponível")
    return records


def _collect(config: MonitorConfig, stop: Event) -> dict[str, Any]:
    """Collect one cycle after scope validation and authorization by run_monitor."""
    sample: dict[str, Any] = {
        "at": _now().isoformat(),
        "targets": [],
        "interfaces": [],
        "neighbors": [],
        "wireless": [],
        "limitations": [],
    }
    limitations = sample["limitations"]
    sample["targets"] = [
        _collect_target(target, config, stop, limitations) for target in config.targets
    ]
    if config.interfaces:
        sample["interfaces"] = _collect_interfaces(config, stop, limitations)
    if config.neighbors:
        for interface in config.interfaces:
            _check_stop(stop)
            try:
                for item in discovery.neighbors(interface):
                    if (
                        item.get("state") != "REACHABLE"
                        or item.get("interface") != interface
                    ):
                        continue
                    mac = normalize_mac(item.get("mac"))
                    try:
                        ip = str(ipaddress.ip_address(item.get("ip")))
                    except ValueError:
                        continue
                    if mac and len(sample["neighbors"]) < 256:
                        sample["neighbors"].append(
                            {"interface": interface, "ip": ip, "mac": mac}
                        )
                    elif mac:
                        limitations.append(
                            "Observações de vizinhos limitadas a 256 por ciclo"
                        )
                        break
            except (DiagnosticsError, OSError):
                limitations.append(f"{interface}: vizinhos indisponíveis")
    if config.wireless:
        for interface in config.interfaces:
            _check_stop(stop)
            result = wireless_status(interface)
            sample["wireless"].append(result)
            if (
                result["status"] != "available"
                or result["security_status"] != "available"
            ):
                limitations.append(f"{interface}: Wi-Fi ou segurança indisponível")
    _check_stop(stop)
    return sample


def _event(
    state: dict[str, Any], at: str, kind: str, subject: str, **details: Any
) -> None:
    state["events"].append({"at": at, "kind": kind, "subject": subject, **details})


def _observe_devices(state: dict[str, Any], sample: dict[str, Any]) -> None:
    seen: dict[tuple[str, str], str] = {}
    for entry in sample["neighbors"]:
        interface, ip, mac = entry["interface"], entry["ip"], entry["mac"]
        key = (interface, ip)
        if key in seen:
            if seen[key] != mac:
                sample["limitations"].append(
                    "Associações IP/MAC conflitantes; duplicata ignorada"
                )
            continue
        seen[key] = mac
        devices = state["devices"]
        device = next(
            (d for d in devices if d["interface"] == interface and d["mac"] == mac),
            None,
        )
        previous = next(
            (
                d
                for d in devices
                if d["interface"] == interface and ip in d["ips"] and d["mac"] != mac
            ),
            None,
        )
        if device is None:
            if len(devices) >= 1024:
                sample["limitations"].append("Inventário limitado a 1024 dispositivos")
                continue
            device = {
                "interface": interface,
                "mac": mac,
                "ips": [],
                "first_seen": sample["at"],
                "last_seen": sample["at"],
            }
            devices.append(device)
            _event(state, sample["at"], "new_device", f"{interface}/{mac}")
        elif ip not in device["ips"] and previous is None:
            _event(state, sample["at"], "mac_new_ip", f"{interface}/{mac}", ip=ip)
        if previous:
            previous["ips"].remove(ip)
            _event(
                state,
                sample["at"],
                "ip_mac_changed",
                f"{interface}/{ip}",
                old_mac=previous["mac"],
                new_mac=mac,
            )
        if ip not in device["ips"]:
            if len(device["ips"]) < 16:
                device["ips"].append(ip)
            else:
                sample["limitations"].append("IPs por dispositivo limitados a 16")
        device["last_seen"] = sample["at"]


def _conditions(
    state: dict[str, Any], sample: dict[str, Any], config: MonitorConfig
) -> list[tuple[str, str, bool | None]]:
    conditions: list[tuple[str, str, bool | None]] = []
    limits = config.thresholds
    for entry, target in zip(sample["targets"], config.targets, strict=True):
        subject = target.host
        icmp = entry["icmp"]
        if icmp is not None:
            known = icmp["status"] != "measurement_error"
            conditions.append(
                ("icmp_no_reply", subject, icmp["received"] == 0 if known else None)
            )
            conditions.append(
                (
                    "loss",
                    subject,
                    icmp["packet_loss_percent"] > limits.loss_percent
                    if known
                    else None,
                )
            )
            rtt = icmp.get("rtt_avg_ms")
            history = [
                item["icmp"]["rtt_avg_ms"]
                for old in state["samples"][-5:]
                for item in old["targets"]
                if item["host"] == subject
                and item["icmp"]
                and item["icmp"].get("rtt_avg_ms") is not None
            ]
            baseline = median(history) if len(history) >= 3 else None
            degraded = rtt is not None and (
                rtt > limits.latency_ms
                or (
                    baseline is not None
                    and baseline > 0
                    and rtt > baseline * limits.latency_factor
                )
            )
            conditions.append(
                ("latency", subject, degraded if rtt is not None else None)
            )
            conditions.append(("measurement", f"icmp/{subject}", not known))
        for item, service in zip(entry["services"], target.services, strict=True):
            subject = f"{target.host}/{service.protocol}/{service.port}"
            status = item["status"]
            success = status in ("connected", "verified", "confirmed")
            known = success or status in (
                "refused",
                "certificate_invalid",
                "handshake_error",
            )
            conditions.append(("measurement", subject, not known))
            if service.expected == "closed":
                conditions.append(
                    (
                        "service",
                        subject,
                        success if status in ("connected", "refused") else None,
                    )
                )
            else:
                conditions.append(("service", subject, not success if known else None))
            if service.protocol == "tls":
                conditions.append(
                    (
                        "certificate",
                        subject,
                        True
                        if status == "certificate_invalid"
                        else (False if status == "verified" else None),
                    )
                )
                days = item.get("expires_in_days")
                conditions.append(
                    (
                        "expiry",
                        subject,
                        days <= limits.tls_expiry_days
                        if status == "verified" and days is not None
                        else None,
                    )
                )
                version = item.get("version")
                acceptable = version in (
                    ("TLSv1.2", "TLSv1.3")
                    if service.min_tls_version == "TLSv1.2"
                    else ("TLSv1.3",)
                )
                conditions.append(
                    (
                        "policy",
                        subject,
                        not acceptable if status == "verified" else None,
                    )
                )
            elif service.protocol == "tcp" and limits.require_tls:
                conditions.append(
                    (
                        "policy",
                        subject,
                        True if success else (False if status == "refused" else None),
                    )
                )
    for interface in sample["interfaces"]:
        utilization = interface["utilization_percent"]
        conditions.append(
            (
                "utilization",
                interface["interface"],
                utilization > limits.utilization_percent
                if utilization is not None
                else None,
            )
        )
        conditions.append(
            (
                "measurement",
                f"interface/{interface['interface']}",
                interface["status"] != "available",
            )
        )
    return conditions


def _evaluate(
    state: dict[str, Any], sample: dict[str, Any], config: MonitorConfig
) -> None:
    required = config.thresholds.consecutive
    for kind, subject, bad in _conditions(state, sample, config):
        key = f"{kind}:{subject}"
        alert = state["alerts"].setdefault(
            key,
            {
                "kind": kind,
                "subject": subject,
                "active": False,
                "bad": 0,
                "good": 0,
                "last_seen": sample["at"],
            },
        )
        alert["last_seen"] = sample["at"]
        if bad is None:
            alert["bad"] = alert["good"] = 0
            continue  # Missing data neither resolves nor confirms a condition.
        alert["bad"] = min(required, alert["bad"] + 1) if bad else 0
        alert["good"] = min(required, alert["good"] + 1) if not bad else 0
        if not alert["active"] and alert["bad"] >= required:
            alert["active"] = True
            _event(state, sample["at"], "alert_opened", subject, condition=kind)
        elif alert["active"] and alert["good"] >= required:
            alert["active"] = False
            _event(state, sample["at"], "alert_recovered", subject, condition=kind)


def _report(state: dict[str, Any]) -> dict[str, Any]:
    availability, performance = [], []
    config = parse_config(state["config"])
    for target in config.targets:
        observations = [
            t
            for s in state["samples"]
            for t in s["targets"]
            if t["host"] == target.host
        ]
        pings = [
            t["icmp"]
            for t in observations
            if t["icmp"] and t["icmp"]["status"] != "measurement_error"
        ]
        sent = sum(p["sent"] for p in pings)
        received = sum(p["received"] for p in pings)
        rtts = [p["rtt_avg_ms"] for p in pings if p["rtt_avg_ms"] is not None]
        if target.icmp:
            availability.append(
                {
                    "host": target.host,
                    "method": "icmp_reply",
                    "samples": len(pings),
                    "unknown_samples": len(observations) - len(pings),
                    "reply_sample_percent": 100
                    * sum(p["received"] > 0 for p in pings)
                    / len(pings)
                    if pings
                    else None,
                }
            )
            performance.append(
                {
                    "host": target.host,
                    "sent": sent,
                    "received": received,
                    "packet_loss_percent": 100 * (sent - received) / sent
                    if sent
                    else None,
                    "mean_sample_rtt_ms": mean(rtts) if rtts else None,
                }
            )
        for service in target.services:
            results = [
                item
                for t in observations
                for item in t["services"]
                if (item["protocol"], item["port"]) == (service.protocol, service.port)
            ]
            good = sum(
                item["status"] in ("connected", "verified", "confirmed")
                for item in results
            )
            failed = sum(
                item["status"] in ("refused", "certificate_invalid", "handshake_error")
                for item in results
            )
            timings = [
                item.get("connect_ms", item.get("elapsed_ms"))
                for item in results
                if item["status"] in ("connected", "verified", "confirmed")
            ]
            timings = [value for value in timings if value is not None]
            performance.append(
                {
                    "host": target.host,
                    "method": service.protocol,
                    "port": service.port,
                    "mean_successful_check_ms": mean(timings) if timings else None,
                }
            )
            availability.append(
                {
                    "host": target.host,
                    "method": service.protocol,
                    "port": service.port,
                    "successful_samples": good,
                    "failed_samples": failed,
                    "unknown_samples": len(results) - good - failed,
                    "success_percent": 100 * good / (good + failed)
                    if good + failed
                    else None,
                }
            )
    alerts = [item for item in state["alerts"].values() if item["active"]]
    problems = [
        {
            "condition": item["kind"],
            "subject": item["subject"],
            "hypothesis": PROBLEMS[item["kind"]],
        }
        for item in alerts
    ]
    changes = [
        event
        for event in state["events"]
        if event["kind"] in ("ip_mac_changed", "mac_new_ip")
    ]
    if changes:
        problems.append(
            {
                "condition": "association_changed",
                "hypothesis": "Associações mudaram; conferir DHCP, mobilidade e "
                "alterações autorizadas. Isso não confirma ataque.",
            }
        )
    limitations = list(
        dict.fromkeys(
            LIMITATIONS + [note for s in state["samples"] for note in s["limitations"]]
        )
    )
    return {
        "samples_retained": len(state["samples"]),
        "devices": state["devices"],
        "availability": availability,
        "performance": performance,
        "interfaces": state["samples"][-1]["interfaces"] if state["samples"] else [],
        "wireless": state["samples"][-1]["wireless"] if state["samples"] else [],
        "events": state["events"],
        "alerts": alerts,
        "possible_problems": problems,
        "limitations": limitations,
        "history": state["samples"],
        "retention": {"days": config.retention_days, "max_samples": config.max_samples},
    }


def report(path: Path | None = None) -> dict[str, Any]:
    """Read the latest atomic snapshot without probing or blocking a running monitor."""
    state = load_state(path or default_history_path())
    if state is None:
        raise DiagnosticsError("histórico de monitoramento não encontrado")
    retain(state, parse_config(state["config"]), _now())
    return _report(state)


def run_monitor(
    config: MonitorConfig,
    *,
    authorized: bool = False,
    path: Path | None = None,
    cycles: int = 1,
    stop: Event | None = None,
) -> dict[str, Any]:
    """Monitor serially with persistent cadence, bounded retention and cancellation."""
    authorize(authorized)
    config = parse_config(asdict(config))
    integer(cycles, "cycles", 1, 10000)
    path = path or default_history_path()
    stop = stop if stop is not None else Event()
    completed, interrupted = 0, False
    with locked(path):
        state = load_state(path)
        if state is None:
            state = {
                "version": 1,
                "config": asdict(config),
                "samples": [],
                "events": [],
                "devices": [],
                "alerts": {},
                "next_run_at": None,
            }
        elif parse_config(state["config"]) != config:
            raise DiagnosticsError(
                "configuração diferente do histórico; use outro --state-file"
            )
        try:
            for _ in range(cycles):
                _check_stop(stop)
                retain(state, config, _now())
                if state["next_run_at"]:
                    delay = min(
                        config.interval_seconds,
                        max(
                            0,
                            (timestamp(state["next_run_at"]) - _now()).total_seconds(),
                        ),
                    )
                    if stop.wait(delay):
                        raise InterruptedError
                _check_stop(stop)
                state["next_run_at"] = (
                    _now() + timedelta(seconds=config.interval_seconds)
                ).isoformat()
                save_state(
                    path, state
                )  # Reserve cadence before any probes, also across restarts.
                sample = _collect(config, stop)
                _observe_devices(state, sample)
                _evaluate(state, sample, config)
                state["samples"].append(sample)
                state["next_run_at"] = (
                    _now() + timedelta(seconds=config.interval_seconds)
                ).isoformat()
                retain(state, config, _now())
                save_state(path, state)
                completed += 1
        except (KeyboardInterrupt, InterruptedError):
            interrupted = True
            # Discard any in-memory edits interrupted before atomic commit.
            state = load_state(path) or state
        retain(state, config, _now())
        return {
            **_report(state),
            "cycles_completed": completed,
            "interrupted": interrupted,
        }
