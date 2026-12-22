"""Discovery and inventory tests with synthetic data only."""

import json
import stat
import subprocess
from datetime import UTC, datetime, timedelta

import pytest

from netatlas import discovery, inventory
from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError

LOCAL = {
    "name": "eth0",
    "state": "up",
    "address_status": "available",
    "ipv4": [{"address": "192.0.2.9", "prefix": 24}],
    "ipv6": [{"address": "2001:db8::1", "prefix": 64}],
}


def test_neighbor_table_parser(monkeypatch):
    captured = []

    def fake_ip(command):
        captured.append(command)
        return [
            {
                "dst": "192.0.2.10",
                "lladdr": "00:11:22:33:44:55",
                "dev": "eth0",
                "state": ["REACHABLE"],
            },
            {"dst": "2001:db8::2", "dev": "eth0", "state": "INCOMPLETE"},
            {"dst": "invalid", "dev": "eth0"},
        ]

    monkeypatch.setattr(discovery, "_ip_json", fake_ip)
    result = discovery.neighbors("eth0")
    assert result[0]["mac"] == "00:11:22:33:44:55"
    assert result[1]["mac"] is None
    assert captured == [["ip", "-j", "neigh", "show", "dev", "eth0"]]
    with pytest.raises(DiagnosticsError, match="interface"):
        discovery.neighbors("-bad")


def test_neighbor_proc_fallback(tmp_path, monkeypatch):
    path = tmp_path / "arp"
    path.write_text(
        "IP address HW type Flags HW address Mask Device\n"
        "192.0.2.10 0x1 0x2 00:11:22:33:44:55 * eth0\n"
    )
    monkeypatch.setattr(
        discovery,
        "_ip_json",
        lambda command: (_ for _ in ()).throw(DiagnosticsError("netlink bloqueado")),
    )
    result = discovery.neighbors("eth0", path)
    assert result[0]["source"] == "proc_arp"
    assert result[0]["state"] == "UNKNOWN"


def test_scope_restricted_to_small_on_link_network(monkeypatch):
    monkeypatch.setattr(discovery, "list_interfaces", lambda: [LOCAL])
    scope, targets = discovery._scan_targets("192.0.2.8/30", "eth0")
    assert str(scope) == "192.0.2.8/30"
    assert targets == ["192.0.2.10"]
    assert discovery._scan_targets("2001:db8::/126", "eth0")[1] == [
        "2001:db8::2",
        "2001:db8::3",
    ]
    with pytest.raises(DiagnosticsError, match="excede"):
        discovery._scan_targets("192.0.2.0/24", "eth0")
    with pytest.raises(DiagnosticsError, match="enlace"):
        discovery._scan_targets("198.51.100.0/30", "eth0")
    with pytest.raises(DiagnosticsError, match="CIDR"):
        discovery._scan_targets("192.0.2.9/30", "eth0")


def test_arp_and_ndp_probes(monkeypatch):
    commands = []

    def fake_run(command, timeout):
        commands.append((command, timeout))
        if command[0] == "arping":
            output = "Unicast reply from 192.0.2.10 [00:11:22:33:44:55]  1ms\n"
        else:
            output = "00:11:22:33:44:66\n"
        return subprocess.CompletedProcess(command, 0, output, "")

    monkeypatch.setattr(discovery, "_run", fake_run)
    assert discovery._probe("192.0.2.10", "eth0", 1) == "00:11:22:33:44:55"
    assert discovery._probe("2001:db8::2", "eth0", 1) == "00:11:22:33:44:66"
    assert commands[0][0][:4] == ["arping", "-f", "-c", "1"]
    assert commands[1][0][:7] == ["ndisc6", "-n", "-1", "-q", "-r", "1", "-w"]


def test_oui_lookup_and_random_mac(tmp_path):
    csv_file = tmp_path / "oui.csv"
    csv_file.write_text("Assignment,Organization Name\n001122,Example Labs\n")
    ouis = inventory.load_oui(csv_file)
    assert inventory.manufacturer("00:11:22:33:44:55", ouis) == "Example Labs"
    assert inventory.manufacturer("02:11:22:33:44:55", ouis) is None
    assert inventory.normalize_mac("ff:ff:ff:ff:ff:ff") is None
    with pytest.raises(DiagnosticsError, match="CSV"):
        inventory.load_oui(tmp_path / "missing.csv")


def test_inventory_new_changed_and_cooldown(tmp_path):
    state = tmp_path / "devices.json"
    first = datetime(2026, 1, 1, tzinfo=UTC)
    a = {"interface": "eth0", "ip": "192.0.2.10", "mac": "00:11:22:33:44:55"}
    b = {"interface": "eth0", "ip": "192.0.2.10", "mac": "00:11:23:33:44:55"}
    inventory.reserve_scan(state, "eth0", first)
    with pytest.raises(DiagnosticsError, match="aguarde"):
        inventory.reserve_scan(state, "eth0", first + timedelta(seconds=10))
    report = inventory.observe(state, [a], first, {"001122": "Example Labs"})
    assert len(report["new_devices"]) == 1
    assert report["devices"][0]["manufacturer"] == "Example Labs"
    later = first + timedelta(minutes=2)
    report = inventory.observe(state, [b], later, {})
    assert report["changed_associations"][0]["type"] == "ip_mac_changed"
    assert report["devices"][0]["ips"] == []
    assert report["devices"][1]["last_seen"] == later.isoformat()
    assert stat.S_IMODE(state.stat().st_mode) == 0o600
    assert len(json.loads(state.read_text())["devices"]) == 2


def test_existing_mac_new_ip_and_observation_time(tmp_path):
    state = tmp_path / "devices.lock"
    first = datetime(2026, 1, 1, tzinfo=UTC)
    entry = {"interface": "eth0", "ip": "192.0.2.10", "mac": "00:11:22:33:44:55"}
    inventory.observe(state, [entry], first, {})
    later = first + timedelta(minutes=1)
    newer = {**entry, "ip": "192.0.2.11", "observed_at": later.isoformat()}
    result = inventory.observe(state, [newer], later + timedelta(minutes=1), {})
    assert result["changed_associations"][0]["type"] == "mac_new_ip"
    assert result["devices"][0]["last_seen"] == later.isoformat()
    assert (tmp_path / "devices.lock.lock").exists()


def test_scan_requires_authorization_and_records_reply(tmp_path, monkeypatch):
    monkeypatch.setattr(discovery, "list_interfaces", lambda: [LOCAL])
    monkeypatch.setattr(discovery.shutil, "which", lambda tool: "/bin/mock")
    monkeypatch.setattr(
        discovery, "_probe", lambda ip, interface, timeout: "00:11:22:33:44:55"
    )
    state = tmp_path / "devices.json"
    with pytest.raises(DiagnosticsError, match="autorização"):
        discovery.scan("192.0.2.8/30", "eth0", state_path=state)
    result = discovery.scan("192.0.2.8/30", "eth0", authorized=True, state_path=state)
    assert result["probed"] == result["responded"] == 1
    assert result["protocol"] == "ARP"
    assert len(result["new_devices"]) == 1
    with pytest.raises(DiagnosticsError, match="aguarde"):
        discovery.scan("192.0.2.8/30", "eth0", authorized=True, state_path=state)


def test_scan_ipv6_and_missing_tool(tmp_path, monkeypatch):
    monkeypatch.setattr(discovery, "list_interfaces", lambda: [LOCAL])
    state = tmp_path / "devices.json"
    monkeypatch.setattr(discovery.shutil, "which", lambda tool: None)
    with pytest.raises(DiagnosticsError, match="ndisc6"):
        discovery.scan("2001:db8::/127", "eth0", authorized=True, state_path=state)
    assert not state.exists()
    monkeypatch.setattr(discovery.shutil, "which", lambda tool: "/bin/mock")
    monkeypatch.setattr(discovery, "_probe", lambda ip, interface, timeout: None)
    result = discovery.scan("2001:db8::/127", "eth0", authorized=True, state_path=state)
    assert result["protocol"] == "NDP"
    assert result["responded"] == 0


def test_devices_updates_only_reachable_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(
        discovery,
        "neighbors",
        lambda interface: [
            {
                "ip": "192.0.2.10",
                "mac": "00:11:22:33:44:55",
                "interface": "eth0",
                "state": "REACHABLE",
            },
            {
                "ip": "192.0.2.11",
                "mac": "00:11:22:33:44:66",
                "interface": "eth0",
                "state": "STALE",
            },
        ],
    )
    report = discovery.devices(state_path=tmp_path / "devices.json")
    assert len(report["neighbor_entries"]) == 2
    assert len(report["devices"]) == 1
    assert report["devices"][0]["ips"] == ["192.0.2.10"]


def test_corrupt_inventory_is_reported(tmp_path):
    state = tmp_path / "devices.json"
    state.write_text('{"devices": [{}], "last_scans": {}}')
    with pytest.raises(DiagnosticsError, match="inválido"):
        inventory.read_devices(state)


def test_cli_discovery_cached_and_authorization(tmp_path, capsys):
    state = tmp_path / "devices.json"
    assert main(["discovery", "devices", "--cached", "--state-file", str(state)]) == 0
    assert json.loads(capsys.readouterr().out)["devices"] == []
    with pytest.raises(SystemExit) as error:
        main(["discovery", "scan", "192.0.2.8/30", "--interface", "eth0"])
    assert error.value.code == 2
