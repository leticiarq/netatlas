"""Synthetic periodic measurements and private-history integration; no traffic."""

import copy
import json
import os
import signal
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from threading import Event

import pytest

from netatlas import monitor_store as store
from netatlas import monitoring as monitor
from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError
from netatlas.monitor_config import parse_config

HOST = "192.0.2.1"


class ClockStop:
    def __init__(self, clock):
        self.clock = clock
        self.cancelled = False
        self.delays = []

    def is_set(self):
        return self.cancelled

    def wait(self, seconds):
        self.delays.append(seconds)
        self.clock[0] += timedelta(seconds=seconds)
        return self.cancelled


@pytest.fixture
def clock(monkeypatch):
    now = [datetime(2026, 12, 23, tzinfo=UTC)]
    monkeypatch.setattr(monitor, "_now", lambda: now[0])
    return now


def config(**options):
    return parse_config({"targets": [{"host": HOST}], "interval_seconds": 5, **options})


def sample(config, rtt=10, received=3, status=None):
    ping = {
        "status": status or ("replied" if received else "no_reply"),
        "sent": 3,
        "received": received,
        "packet_loss_percent": (3 - received) * 100 / 3,
        "rtt_avg_ms": rtt,
        "rtt_min_ms": rtt,
        "rtt_max_ms": rtt,
    }
    return {
        "at": monitor._now().isoformat(),
        "targets": [{"host": HOST, "icmp": ping, "services": []}],
        "interfaces": [],
        "neighbors": [],
        "wireless": [],
        "limitations": [],
    }


def inject(monkeypatch, measurements):
    iterator = iter(measurements)

    def collect(config, stop):
        item = next(iterator)
        if isinstance(item, BaseException):
            raise item
        result = copy.deepcopy(item)
        result["at"] = monitor._now().isoformat()
        return result

    monkeypatch.setattr(monitor, "_collect", collect)


@pytest.mark.parametrize(
    "raw",
    [
        {},
        {"targets": "bad"},
        {"targets": [{"host": "-bad"}]},
        {"targets": [{"host": HOST, "icmp": False}]},
        {"targets": [{"host": HOST, "icmp": 1}]},
        {"interfaces": ["-i"]},
        {"interfaces": ["lo", "lo"]},
        {"interfaces": ["lo"], "neighbors": 1},
        {"targets": [{"host": HOST}], "wireless": True},
        {"targets": [{"host": HOST}], "interval_seconds": 0},
        {"targets": [{"host": HOST}], "timeout_seconds": float("nan")},
        {"targets": [{"host": HOST}], "interval_seconds": float("inf")},
        {"targets": [{"host": HOST}], "max_samples": True},
        {"targets": [{"host": HOST}], "retention_days": 0},
        {"targets": [{"host": HOST}], "password": "not-accepted"},
        {"targets": [{"host": HOST}], "thresholds": {"consecutive": 0}},
        {"targets": [{"host": HOST, "services": [{"protocol": "tcp", "port": 65536}]}]},
        {"targets": [{"host": HOST, "services": [{"protocol": "http", "port": 80}]}]},
        {
            "targets": [
                {
                    "host": HOST,
                    "services": [
                        {"protocol": "tls", "port": 443, "expected": "closed"}
                    ],
                }
            ]
        },
        {"targets": [{"host": HOST}, {"host": HOST}]},
    ],
)
def test_config_rejected_before_probes(raw):
    with pytest.raises(DiagnosticsError):
        parse_config(raw)


def test_limits_and_typed_api_authorization(tmp_path, monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("medição iniciada antes de validar configuração/autorização")

    monkeypatch.setattr(monitor, "_collect", blocked)
    path = tmp_path / "history.json"
    with pytest.raises(DiagnosticsError, match="autorização"):
        monitor.run_monitor(config(), path=path)
    with pytest.raises(DiagnosticsError, match="cycles"):
        monitor.run_monitor(config(), path=path, authorized=True, cycles=0)
    with pytest.raises(DiagnosticsError, match="interval_seconds"):
        monitor.run_monitor(
            replace(config(), interval_seconds=0), path=path, authorized=True
        )
    assert not path.exists()


def test_alert_confirmation_dedup_recovery_and_report(tmp_path, monkeypatch, clock):
    cfg = config()
    values = [sample(cfg, 200)] * 5 + [sample(cfg)] * 2
    inject(monkeypatch, values)
    stop = ClockStop(clock)
    path = tmp_path / "history.json"
    result = monitor.run_monitor(cfg, path=path, authorized=True, cycles=7, stop=stop)
    assert result["cycles_completed"] == 7
    assert result["alerts"] == []
    transitions = [(e["kind"], e.get("condition")) for e in result["events"]]
    assert transitions == [("alert_opened", "latency"), ("alert_recovered", "latency")]
    assert stop.delays == [5] * 6
    assert result["availability"][0]["reply_sample_percent"] == 100
    assert monitor.report(path)["samples_retained"] == 7
    assert os.stat(path).st_mode & 0o777 == 0o600


def test_relative_degradation_and_unknown_does_not_recover(
    tmp_path, monkeypatch, clock
):
    cfg = config(thresholds={"consecutive": 1, "latency_factor": 2})
    values = [sample(cfg, 10)] * 3 + [
        sample(cfg, 40),
        sample(cfg, None, 0, "measurement_error"),
    ]
    inject(monkeypatch, values)
    result = monitor.run_monitor(
        cfg, path=tmp_path / "history", authorized=True, cycles=5, stop=ClockStop(clock)
    )
    assert {a["kind"] for a in result["alerts"]} == {"latency", "measurement"}
    assert result["availability"][0]["unknown_samples"] == 1
    assert result["performance"][0]["sent"] == 12


def test_loss_no_reply_and_retention(tmp_path, monkeypatch, clock):
    cfg = config(max_samples=2, thresholds={"consecutive": 1})
    inject(monkeypatch, [sample(cfg, None, 0)] * 3)
    path = tmp_path / "history"
    result = monitor.run_monitor(
        cfg, path=path, authorized=True, cycles=3, stop=ClockStop(clock)
    )
    assert result["samples_retained"] == 2
    assert result["performance"][0]["packet_loss_percent"] == 100
    assert {a["kind"] for a in result["alerts"]} == {"loss", "icmp_no_reply"}
    clock[0] += timedelta(days=8)
    assert monitor.report(path)["samples_retained"] == 0
    assert monitor.report(path)["alerts"] == []
    assert monitor.report(path)["availability"][0]["reply_sample_percent"] is None


def test_restart_cadence_and_config_change(tmp_path, monkeypatch, clock):
    cfg = config()
    inject(monkeypatch, [sample(cfg)] * 2)
    path = tmp_path / "history"
    monitor.run_monitor(cfg, path=path, authorized=True, stop=ClockStop(clock))
    stop = ClockStop(clock)
    monitor.run_monitor(cfg, path=path, authorized=True, stop=stop)
    assert stop.delays == [5]
    with pytest.raises(DiagnosticsError, match="configuração diferente"):
        monitor.run_monitor(config(max_samples=2), path=path, authorized=True)


def test_stop_before_cycle_and_during_wait(tmp_path, monkeypatch, clock):
    stop = Event()
    stop.set()
    result = monitor.run_monitor(
        config(), path=tmp_path / "empty", authorized=True, stop=stop
    )
    assert result["interrupted"] and result["cycles_completed"] == 0
    assert not (tmp_path / "empty").exists()
    inject(monkeypatch, [sample(config())])
    path = tmp_path / "history"
    monitor.run_monitor(config(), path=path, authorized=True, stop=ClockStop(clock))
    stop = ClockStop(clock)

    def cancel(seconds):
        stop.cancelled = True
        return True

    stop.wait = cancel
    result = monitor.run_monitor(config(), path=path, authorized=True, stop=stop)
    assert result["cycles_completed"] == 0 and result["interrupted"]


def test_keyboard_interrupt_preserves_previous_cycle(tmp_path, monkeypatch, clock):
    cfg = config()
    inject(monkeypatch, [sample(cfg), KeyboardInterrupt()])
    path = tmp_path / "history"
    result = monitor.run_monitor(
        cfg, path=path, authorized=True, cycles=2, stop=ClockStop(clock)
    )
    assert result["interrupted"] and result["cycles_completed"] == 1
    assert monitor.report(path)["samples_retained"] == 1
    assert store.load_state(path)["next_run_at"] is not None


def test_concurrent_monitor_refused(tmp_path):
    path = tmp_path / "history"
    with store.locked(path):
        with pytest.raises(DiagnosticsError, match="já está em execução"):
            monitor.run_monitor(config(), path=path, authorized=True)


def test_atomic_save_failure_keeps_old_history(tmp_path, monkeypatch, clock):
    inject(monkeypatch, [sample(config())])
    path = tmp_path / "history"
    monitor.run_monitor(config(), path=path, authorized=True, stop=ClockStop(clock))
    previous = path.read_bytes()

    def failed(*args):
        raise OSError("synthetic disk failure")

    monkeypatch.setattr(store.os, "replace", failed)
    with pytest.raises(DiagnosticsError, match="salvar"):
        store.save_state(path, store.load_state(path))
    assert path.read_bytes() == previous
    assert not list(tmp_path.glob(".monitor-*"))


def test_private_files_symlink_fifo_invalid_json(tmp_path):
    path = tmp_path / "history"
    path.write_text("{}")
    with pytest.raises(DiagnosticsError, match="0600"):
        store.load_state(path)
    path.chmod(0o600)
    with pytest.raises(DiagnosticsError, match="inválido"):
        store.load_state(path)
    link = tmp_path / "symlink"
    link.symlink_to(path)
    with pytest.raises(DiagnosticsError):
        store.load_state(link)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(DiagnosticsError, match="regular"):
        store.read_json(fifo, 100)
    path.write_text('{"targets": NaN}')
    with pytest.raises(DiagnosticsError, match="JSON inválido"):
        store.load_config(path)


def test_cli_requires_authorization_and_report_is_offline(
    tmp_path, monkeypatch, clock, capsys
):
    cfg = config()
    inject(monkeypatch, [sample(cfg)])
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps({"targets": [{"host": HOST}]}))
    path = tmp_path / "history"
    with pytest.raises(SystemExit) as error:
        main(["monitor", "run", "--config", str(cfg_path)])
    assert error.value.code == 2
    capsys.readouterr()
    previous = signal.getsignal(signal.SIGTERM)
    assert (
        main(
            [
                "monitor",
                "run",
                "--config",
                str(cfg_path),
                "--state-file",
                str(path),
                "--authorized",
            ]
        )
        == 0
    )
    assert signal.getsignal(signal.SIGTERM) == previous
    assert json.loads(capsys.readouterr().out)["cycles_completed"] == 1
    assert main(["monitor", "report", "--state-file", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["samples_retained"] == 1


def test_actual_collect_integration_whitelists_data(tmp_path, monkeypatch, clock):
    cfg = parse_config(
        {
            "targets": [
                {
                    "host": HOST,
                    "services": [
                        {"protocol": "tcp", "port": 22, "expected": "closed"},
                        {"protocol": "tls", "port": 443, "min_tls_version": "TLSv1.3"},
                        {"protocol": "udp_dns", "port": 53},
                    ],
                }
            ],
            "interfaces": ["lab0"],
            "neighbors": True,
            "wireless": True,
            "thresholds": {"consecutive": 1, "require_tls": True},
        }
    )
    monkeypatch.setattr(
        monitor.diagnostics, "ping", lambda *a, **kw: sample(cfg)["targets"][0]["icmp"]
    )

    def tcp(host, port, **options):
        assert (host, port) == (HOST, 22) and options["authorized"] is True
        return {"status": "connected", "connect_ms": 1, "error": "PRIVATE_REMOTE_TEXT"}

    monkeypatch.setattr(monitor.protocols, "tcp_check", tcp)
    monkeypatch.setattr(
        monitor.protocols,
        "tls_check",
        lambda *a, **kw: {
            "status": "verified",
            "version": "TLSv1.2",
            "expires_in_days": 10,
            "not_after": "2027-01-02T00:00:00+00:00",
        },
    )
    monkeypatch.setattr(
        monitor.protocols, "udp_check", lambda *a, **kw: {"status": "inconclusive"}
    )
    monkeypatch.setattr(
        monitor,
        "list_interfaces",
        lambda: [{"name": "lab0", "state": "up", "link_speed_mbps": 100}],
    )
    monkeypatch.setattr(
        monitor.diagnostics,
        "observed_rates",
        lambda **kw: [
            {
                "interface": "lab0",
                "rx_bits_per_second": 90e6,
                "tx_bits_per_second": 10e6,
            }
        ],
    )
    monkeypatch.setattr(
        monitor.discovery,
        "neighbors",
        lambda interface: [
            {
                "interface": interface,
                "ip": HOST,
                "mac": "02:00:00:00:00:01",
                "state": "REACHABLE",
            },
            {
                "interface": interface,
                "ip": "192.0.2.2",
                "mac": "02:00:00:00:00:02",
                "state": "STALE",
            },
        ],
    )
    monkeypatch.setattr(
        monitor,
        "wireless_status",
        lambda interface: {
            "interface": interface,
            "status": "unavailable",
            "security_status": "unavailable",
        },
    )
    result = monitor.run_monitor(cfg, path=tmp_path / "history", authorized=True)
    assert "PRIVATE_REMOTE_TEXT" not in json.dumps(result)
    assert len(result["devices"]) == 1
    assert result["history"][0]["interfaces"][0]["utilization_percent"] == 90
    assert {a["kind"] for a in result["alerts"]} == {
        "policy",
        "service",
        "expiry",
        "utilization",
        "measurement",
    }
    assert result["availability"][-1]["unknown_samples"] == 1


def test_device_change_events_do_not_repeat(tmp_path, monkeypatch, clock):
    cfg = config(interfaces=["lab0"], neighbors=True)
    first = sample(cfg)
    first["neighbors"] = [{"interface": "lab0", "ip": HOST, "mac": "02:00:00:00:00:01"}]
    changed = copy.deepcopy(first)
    changed["neighbors"][0]["mac"] = "02:00:00:00:00:02"
    inject(monkeypatch, [first, first, changed, changed])
    result = monitor.run_monitor(
        cfg, path=tmp_path / "history", authorized=True, cycles=4, stop=ClockStop(clock)
    )
    assert [e["kind"] for e in result["events"]] == [
        "new_device",
        "new_device",
        "ip_mac_changed",
    ]
    assert any(
        p["condition"] == "association_changed" for p in result["possible_problems"]
    )


def test_tls_validation_failure_and_recovery_requires_verified_data(
    tmp_path, monkeypatch, clock
):
    cfg = parse_config(
        {
            "targets": [
                {
                    "host": HOST,
                    "icmp": False,
                    "services": [{"protocol": "tls", "port": 443}],
                }
            ],
            "thresholds": {"consecutive": 1},
        }
    )

    def measurement(status):
        value = sample(cfg)
        value["targets"][0]["icmp"] = None
        value["targets"][0]["services"] = [
            {"protocol": "tls", "port": 443, "status": status}
        ]
        return value

    inject(monkeypatch, [measurement("certificate_invalid"), measurement("refused")])
    path = tmp_path / "history"
    result = monitor.run_monitor(
        cfg, path=path, authorized=True, cycles=2, stop=ClockStop(clock)
    )
    assert "certificate" in {a["kind"] for a in result["alerts"]}


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda state: state["samples"][0]["targets"][0].update(
            host="other.example.test"
        ),
        lambda state: state["samples"][0]["targets"][0].update(services=[{}]),
        lambda state: state["samples"][0]["targets"][0].update(
            icmp={"status": "invented"}
        ),
        lambda state: state["alerts"].update(
            {
                "bad": {
                    "active": True,
                    "bad": 1,
                    "good": 0,
                    "kind": "invented",
                    "subject": HOST,
                    "last_seen": "2026-12-23T00:00:00+00:00",
                }
            }
        ),
        lambda state: state.update(next_run_at="2026-12-23"),
        lambda state: state["samples"][0].update(
            wireless=[{"interface": "wlan0", "ssid": "UNWANTED"}]
        ),
    ],
)
def test_corrupt_nested_state_is_rejected(tmp_path, monkeypatch, clock, corrupt):
    inject(monkeypatch, [sample(config())])
    path = tmp_path / "history"
    monitor.run_monitor(config(), path=path, authorized=True, stop=ClockStop(clock))
    state = json.loads(path.read_text())
    corrupt(state)
    path.write_text(json.dumps(state))
    with pytest.raises(DiagnosticsError):
        monitor.report(path)


def test_serialization_byte_limit_removes_old_rows(tmp_path, monkeypatch, clock):
    cfg = config()
    inject(monkeypatch, [sample(cfg)])
    path = tmp_path / "history"
    monitor.run_monitor(cfg, path=path, authorized=True, stop=ClockStop(clock))
    state = store.load_state(path)
    state["samples"] *= 100
    monkeypatch.setattr(store, "MAX_STATE_BYTES", 2500)
    store.save_state(path, state)
    assert path.stat().st_size <= 2500
    assert 0 < len(store.load_state(path)["samples"]) < 100


def test_unavailable_collect_does_not_invent_connectivity(tmp_path, monkeypatch, clock):
    cfg = config(interfaces=["lab0"], neighbors=True)

    def unavailable(*args, **kwargs):
        raise DiagnosticsError("PRIVATE_ERROR")

    monkeypatch.setattr(monitor.diagnostics, "ping", unavailable)
    monkeypatch.setattr(monitor, "list_interfaces", unavailable)
    monkeypatch.setattr(monitor.discovery, "neighbors", unavailable)
    result = monitor.run_monitor(cfg, path=tmp_path / "history", authorized=True)
    assert result["availability"][0]["unknown_samples"] == 1
    assert result["performance"][0]["packet_loss_percent"] is None
    assert result["interfaces"][0]["utilization_percent"] is None
    assert "PRIVATE_ERROR" not in json.dumps(result)
    assert monitor.report(tmp_path / "history")["samples_retained"] == 1


def test_stop_after_probe_prevents_next_service(tmp_path, monkeypatch, clock):
    cfg = parse_config(
        {"targets": [{"host": HOST, "services": [{"protocol": "tcp", "port": 80}]}]}
    )
    stop = Event()

    def ping(*args, **kwargs):
        stop.set()
        return sample(cfg)["targets"][0]["icmp"]

    def forbidden(*args, **kwargs):
        pytest.fail("serviço iniciado depois do cancelamento")

    monkeypatch.setattr(monitor.diagnostics, "ping", ping)
    monkeypatch.setattr(monitor.protocols, "tcp_check", forbidden)
    result = monitor.run_monitor(
        cfg, path=tmp_path / "history", authorized=True, stop=stop
    )
    assert result["interrupted"] and result["samples_retained"] == 0


def test_report_reads_snapshot_while_monitor_lock_is_held(tmp_path, monkeypatch, clock):
    inject(monkeypatch, [sample(config())])
    path = tmp_path / "history"
    monitor.run_monitor(config(), path=path, authorized=True, stop=ClockStop(clock))
    with store.locked(path):
        assert monitor.report(path)["samples_retained"] == 1


def test_documented_config_is_valid():
    from pathlib import Path

    path = Path(__file__).parents[1] / "docs" / "monitoring.example.json"
    cfg = store.load_config(path)
    assert cfg.targets[0].services[1].expected == "closed"


def test_sigterm_requests_cooperative_stop_and_restores_handler(
    tmp_path, monkeypatch, capsys
):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"targets": [{"host": HOST}]}))
    previous = signal.getsignal(signal.SIGTERM)

    def run(config, **options):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        assert options["stop"].is_set()
        return {"interrupted": True}

    monkeypatch.setattr("netatlas.cli.run_monitor", run)
    main(["monitor", "run", "--config", str(path), "--authorized"])
    assert json.loads(capsys.readouterr().out)["interrupted"]
    assert signal.getsignal(signal.SIGTERM) == previous


def test_interruption_before_commit_returns_only_committed_state(
    tmp_path, monkeypatch, clock
):
    cfg = config()
    inject(monkeypatch, [sample(cfg)])

    def interrupted(state, measurement, policy):
        state["events"].append(
            {"at": measurement["at"], "kind": "new_device", "subject": "partial"}
        )
        raise KeyboardInterrupt

    monkeypatch.setattr(monitor, "_evaluate", interrupted)
    path = tmp_path / "history"
    result = monitor.run_monitor(cfg, path=path, authorized=True, stop=ClockStop(clock))
    assert result["interrupted"] and result["events"] == []
    assert monitor.report(path)["events"] == []
