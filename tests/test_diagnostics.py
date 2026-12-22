"""Deterministic diagnostics tests; no network probes are sent."""

import json
import subprocess

import pytest

from netatlas import diagnostics, interfaces
from netatlas.cli import main


def completed(command, output, code=0):
    return subprocess.CompletedProcess(command, code, output, "")


def test_external_tool_errors(monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(interfaces.subprocess, "run", missing)
    with pytest.raises(interfaces.DiagnosticsError, match="indisponível"):
        interfaces._run(["ping"])

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("ping", 1)

    monkeypatch.setattr(interfaces.subprocess, "run", timeout)
    with pytest.raises(interfaces.DiagnosticsError, match="tempo esgotado"):
        interfaces._run(["ping"])

    def denied(*args, **kwargs):
        raise PermissionError("acesso negado")

    monkeypatch.setattr(interfaces.subprocess, "run", denied)
    with pytest.raises(interfaces.DiagnosticsError, match="não foi possível executar"):
        interfaces._run(["ping"])


@pytest.mark.parametrize("destination", ["", "-c", "bad name", "224.0.0.1", "::"])
def test_invalid_destination(destination):
    with pytest.raises(interfaces.DiagnosticsError):
        diagnostics.validate_destination(destination)


def test_ipv6_loopback_is_a_valid_unicast_destination():
    assert diagnostics.validate_destination("::1") == "::1"


def test_ping_metrics_and_limits(monkeypatch):
    output = (
        "64 bytes from 127.0.0.1: time=1.0 ms\n"
        "64 bytes from 127.0.0.1: time=3.0 ms\n"
        "3 packets transmitted, 2 received, 33% packet loss\n"
    )
    calls = []

    def fake_run(command, timeout):
        calls.append((command, timeout))
        return completed(command, output, 1)

    monkeypatch.setattr(diagnostics, "_run", fake_run)
    result = diagnostics.ping("127.0.0.1", count=3)
    assert result["sent"] == 3
    assert result["received"] == 2
    assert result["packet_loss_percent"] == pytest.approx(100 / 3)
    assert result["rtt_min_ms"] == 1
    assert result["rtt_avg_ms"] == 2
    assert result["rtt_max_ms"] == 3
    assert result["delay_variation_ms"] == 2
    assert calls[0][0][-2:] == ["--", "127.0.0.1"]
    with pytest.raises(interfaces.DiagnosticsError, match="count"):
        diagnostics.ping("127.0.0.1", count=11)


def test_ping_zero_replies(monkeypatch):
    monkeypatch.setattr(
        diagnostics,
        "_run",
        lambda command, timeout: completed(
            command, "2 packets transmitted, 0 received\n", 1
        ),
    )
    result = diagnostics.ping("127.0.0.1", count=2)
    assert result["packet_loss_percent"] == 100
    assert result["rtt_avg_ms"] is None
    assert result["delay_variation_ms"] is None


def test_throughput_json_and_missing_tool(monkeypatch):
    payload = {
        "end": {
            "sum_sent": {"bits_per_second": 1200},
            "sum_received": {"bits_per_second": 1100},
        }
    }
    monkeypatch.setattr(
        diagnostics,
        "_run",
        lambda command, timeout: completed(command, json.dumps(payload)),
    )
    assert diagnostics.throughput("localhost")["received_bits_per_second"] == 1100
    assert (
        diagnostics.throughput("localhost")["target_bitrate_bits_per_second"]
        == 10_000_000
    )
    with pytest.raises(interfaces.DiagnosticsError, match="port"):
        diagnostics.throughput("localhost", port=0)
    with pytest.raises(interfaces.DiagnosticsError, match="bitrate_mbps"):
        diagnostics.throughput("localhost", bitrate_mbps=101)
    monkeypatch.setattr(
        diagnostics,
        "_run",
        lambda command, timeout: (_ for _ in ()).throw(
            interfaces.DiagnosticsError("ferramenta indisponível: iperf3")
        ),
    )
    with pytest.raises(interfaces.DiagnosticsError, match="indisponível"):
        diagnostics.throughput("localhost")


def test_observed_rates(tmp_path, monkeypatch):
    statistics = tmp_path / "eth0" / "statistics"
    statistics.mkdir(parents=True)
    (statistics / "rx_bytes").write_text("100")
    (statistics / "tx_bytes").write_text("200")
    clock = iter([1.0, 3.0])
    monkeypatch.setattr(diagnostics.time, "monotonic", lambda: next(clock))

    def advance(_duration):
        (statistics / "rx_bytes").write_text("300")
        (statistics / "tx_bytes").write_text("600")

    monkeypatch.setattr(diagnostics.time, "sleep", advance)
    result = diagnostics.observed_rates(1, tmp_path)
    assert result[0]["rx_bits_per_second"] == 800
    assert result[0]["tx_bits_per_second"] == 1600


def test_interfaces_and_gateway(tmp_path, monkeypatch):
    entry = tmp_path / "eth0"
    statistics = entry / "statistics"
    statistics.mkdir(parents=True)
    for name, value in {
        "address": "00:11:22:33:44:55",
        "mtu": "1500",
        "operstate": "up",
        "speed": "1000",
    }.items():
        (entry / name).write_text(value)
    for name in ("rx_errors", "tx_errors", "rx_bytes", "tx_bytes"):
        (statistics / name).write_text("2")

    def fake_ip(command):
        if "address" in command:
            return [
                {
                    "ifname": "eth0",
                    "addr_info": [
                        {"family": "inet", "local": "192.0.2.1", "prefixlen": 24}
                    ],
                }
            ]
        if "-4" in command:
            return [{"dst": "default", "gateway": "192.0.2.254", "dev": "eth0"}]
        return []

    monkeypatch.setattr(interfaces, "_ip_json", fake_ip)
    result = interfaces.list_interfaces(tmp_path)
    assert result[0]["ipv4"] == [{"address": "192.0.2.1", "prefix": 24}]
    assert result[0]["link_speed_mbps"] == 1000
    assert result[0]["rx_errors"] == 2
    assert interfaces.default_gateway()[0]["gateway"] == "192.0.2.254"


def test_local_fallback_when_ip_is_denied(tmp_path, monkeypatch):
    (tmp_path / "eth0").mkdir()
    monkeypatch.setattr(
        interfaces,
        "_ip_json",
        lambda command: (_ for _ in ()).throw(
            interfaces.DiagnosticsError("netlink indisponível")
        ),
    )
    assert interfaces.list_interfaces(tmp_path)[0]["address_status"] == "unavailable"
    (tmp_path / "route").write_text(
        "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
        "eth0 00000000 010200C0 0003 0 0 100 00000000 0 0 0\n"
    )
    assert interfaces.default_gateway(tmp_path)[0]["gateway"] == "192.0.2.1"


def test_cli_requires_authorization(capsys):
    with pytest.raises(SystemExit) as error:
        main(["diagnostics", "ping", "localhost"])
    assert error.value.code == 2
    assert "--authorized" in capsys.readouterr().err


def test_cli_json(monkeypatch, capsys):
    monkeypatch.setattr("netatlas.cli.default_gateway", lambda: [])
    assert main(["gateway"]) == 0
    assert json.loads(capsys.readouterr().out) == []
