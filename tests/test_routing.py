"""Routing integration tests use synthetic tool output and send no probes."""

import json
import subprocess

import pytest

from netatlas import routing
from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError


def test_table_and_route_get_match_ip_json_commands(monkeypatch):
    calls = []

    def fake_ip(command):
        calls.append(command)
        return [{"dst": "default", "gateway": "192.0.2.1", "dev": "eth0"}]

    monkeypatch.setattr(routing, "_ip_json", fake_ip)
    assert routing.routing_table()["ipv4"][0]["gateway"] == "192.0.2.1"
    assert calls == [
        ["ip", "-4", "-j", "route", "show", "table", "all"],
        ["ip", "-6", "-j", "route", "show", "table", "all"],
    ]
    result = routing.route_for("2001:db8::1", "eth0")
    assert calls[-1] == ["ip", "-6", "-j", "route", "get", "2001:db8::1", "oif", "eth0"]
    assert result["destination"] == "2001:db8::1"
    with pytest.raises(DiagnosticsError):
        routing.route_for("example.test")


def test_trace_with_missing_replies_and_multiple_routers(monkeypatch):
    calls = []
    output = (
        "traceroute to 192.0.2.10 (192.0.2.10), 3 hops max, 60 byte packets\n"
        " 1  192.0.2.1  1.200 ms  *  192.0.2.2  2.300 ms\n"
        " 2  * * *\n"
        " 3  192.0.2.10  3.000 ms  3.100 ms  4.200 ms\n"
    )

    def fake_run(command, timeout):
        calls.append((command, timeout))
        return subprocess.CompletedProcess(command, 0, output, "")

    monkeypatch.setattr(routing, "_run", fake_run)
    result = routing.trace("192.0.2.10", authorized=True, max_hops=3, queries=3)
    assert result["destination_responded"]
    assert result["hops"][0]["probes"][2] == {
        "address": "192.0.2.2",
        "rtt_ms": 2.3,
        "annotation": None,
    }
    assert all(item["rtt_ms"] is None for item in result["hops"][1]["probes"])
    assert result["hops"][2]["probes"][1]["address"] == "192.0.2.10"
    assert calls[0][0][-2:] == ["--", "192.0.2.10"]
    assert calls[0][0][1:5] == ["-4", "-n", "-N", "1"]
    assert calls[0][1] == pytest.approx(9 * 1.2 + 5)


def test_trace_ipv6_annotation_and_incomplete_path(monkeypatch):
    output = "traceroute to 2001:db8::10\n1 2001:db8::1 0.125 ms !H\n"
    monkeypatch.setattr(
        routing,
        "_run",
        lambda command, timeout: subprocess.CompletedProcess(command, 0, output, ""),
    )
    result = routing.trace("2001:db8::10", authorized=True, max_hops=1)
    assert result["destination_responded"] is False
    assert result["hops"][0]["probes"][0]["annotation"] == "!H"


@pytest.mark.parametrize(
    "options",
    [
        {"max_hops": 0},
        {"max_hops": 33},
        {"queries": 4},
        {"timeout": float("nan")},
        {"timeout": 4},
        {"interval": 0.1},
        {"interval": float("inf")},
        {"interface": "-bad"},
    ],
)
def test_trace_invalid_limits_never_start_process(options, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("parâmetros inválidos não devem executar processos")

    monkeypatch.setattr(routing, "_run", forbidden)
    with pytest.raises(DiagnosticsError):
        routing.trace("192.0.2.1", authorized=True, **options)


def test_trace_authorization_link_local_and_tool_errors(monkeypatch):
    with pytest.raises(DiagnosticsError, match="autorização"):
        routing.trace("192.0.2.1")
    with pytest.raises(DiagnosticsError, match="interface"):
        routing.trace("fe80::1", authorized=True)
    with pytest.raises(DiagnosticsError, match="unicast"):
        routing.trace("ff02::1", authorized=True)

    def unavailable(*args, **kwargs):
        raise DiagnosticsError("ferramenta indisponível: traceroute")

    monkeypatch.setattr(routing, "_run", unavailable)
    with pytest.raises(DiagnosticsError, match="indisponível"):
        routing.trace("192.0.2.1", authorized=True)


def test_bad_output_and_nonzero_exit_report_errors(monkeypatch):
    for output in (
        "",
        "traceroute header\n",
        "1 router.invalid 1 ms",
        "2 *",
        "1 1.2 ms",
    ):
        with pytest.raises(DiagnosticsError):
            routing.parse_trace(output)
    monkeypatch.setattr(
        routing,
        "_run",
        lambda command, timeout: subprocess.CompletedProcess(
            command, 1, "", "Operation not permitted"
        ),
    )
    with pytest.raises(DiagnosticsError, match="Operation not permitted"):
        routing.trace("192.0.2.1", authorized=True)


def test_cli_routing_and_trace_require_authorization(capsys, monkeypatch):
    monkeypatch.setattr(routing, "_ip_json", lambda command: [])
    assert main(["routing", "table"]) == 0
    assert json.loads(capsys.readouterr().out) == {"ipv4": [], "ipv6": []}
    assert main(["routing", "get", "192.0.2.1"]) == 0
    assert json.loads(capsys.readouterr().out)["routes"] == []
    with pytest.raises(SystemExit) as error:
        main(["routing", "trace", "192.0.2.1"])
    assert error.value.code == 2


def test_cli_trace_ipv6_keeps_interface_and_timeout(capsys, monkeypatch):
    calls = []

    def fake_run(command, timeout):
        calls.append((command, timeout))
        return subprocess.CompletedProcess(command, 0, "1 fe80::1 0.2 ms\n", "")

    monkeypatch.setattr(routing, "_run", fake_run)
    assert (
        main(
            [
                "routing",
                "trace",
                "fe80::1",
                "--authorized",
                "--interface",
                "eth0",
                "--max-hops",
                "1",
                "--timeout",
                "0.5",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert result["destination_responded"]
    assert "-6" in calls[0][0]
    assert calls[0][0][-4:] == ["-i", "eth0", "--", "fe80::1"]
    assert calls[0][1] == pytest.approx(5.7)
