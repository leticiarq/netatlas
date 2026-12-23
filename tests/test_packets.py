"""Synthetic Ethernet PCAP fixtures; no network operations."""

import json
import struct

import pytest

from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError
from netatlas.packets import analyze, capture, interpret


def frame(protocol=6, payload=b"", reverse=False):
    ethernet = bytes.fromhex("0200000000020200000000010800")
    source, destination = (80, 12345) if reverse else (12345, 80)
    if protocol == 6:
        transport = struct.pack(
            "!HHIIBBHHH", source, destination, 1, 0, 80, 2, 1024, 0, 0
        )
    elif protocol == 17:
        transport = struct.pack("!HHHH", 12345, 53, 8 + len(payload), 0)
    else:
        transport = b"\x08\x00\x00\x00"
    ips = (
        (b"\xc0\x00\x02\x02", b"\xc0\x00\x02\x01")
        if reverse
        else (b"\xc0\x00\x02\x01", b"\xc0\x00\x02\x02")
    )
    ip = struct.pack(
        "!BBHHHBBH4s4s",
        69,
        0,
        20 + len(transport) + len(payload),
        1,
        0,
        64,
        protocol,
        0,
        *ips,
    )
    return ethernet + ip + transport + payload


def pcap(path, frames, endian="<", nano=False):
    magic = 0xA1B23C4D if nano else 0xA1B2C3D4
    data = struct.pack(endian + "IHHIIII", magic, 2, 4, 0, 0, 65535, 1)
    for i, packet in enumerate(frames):
        data += (
            struct.pack(endian + "IIII", i + 1, 0, len(packet), len(packet)) + packet
        )
    path.write_bytes(data)
    return path


@pytest.mark.parametrize(
    "endian,nano", [("<", False), (">", False), ("<", True), (">", True)]
)
def test_analysis(tmp_path, endian, nano):
    path = pcap(
        tmp_path / "test.pcap",
        [frame(payload=b"private"), frame(reverse=True)],
        endian,
        nano,
    )
    result = analyze(path)
    assert result["statistics"]["packets"] == 2
    assert len(result["statistics"]["flows"]) == 1
    assert result["packets"][0]["tcp_flags"] == ["SYN"]
    assert "private" not in json.dumps(result)
    assert (
        analyze(path, protocol="TCP", host="192.0.2.1", port=80)["statistics"][
            "packets"
        ]
        == 2
    )
    assert analyze(path, protocol="UDP")["packets"] == []
    assert analyze(path, count=1)["limited"]


def test_protocol_headers(tmp_path):
    dns = struct.pack("!6H", 123, 0x8180, 1, 2, 0, 0)
    packet = interpret(frame(17, dns), 1, 54)
    assert packet["protocols"][-2:] == ["UDP", "DNS"]
    assert packet["headers"]["dns"]["answers"] == 2
    assert interpret(frame(1), 1, 38)["headers"]["icmp"]["type"] == 8
    ethernet = bytes.fromhex("02000000000202000000000186dd")
    ipv6 = struct.pack(
        "!IHBB16s16s", 6 << 28, 8, 17, 64, b"\0" * 16, b"\0" * 15 + b"\1"
    )
    packet = interpret(ethernet + ipv6 + struct.pack("!4H", 100, 200, 8, 0), 1, 62)
    assert packet["protocols"] == ["Ethernet", "IPv6", "UDP"]
    arp = bytes.fromhex("0200000000020200000000010806") + struct.pack(
        "!HHBBH", 1, 0x800, 6, 4, 1
    )
    arp += bytes.fromhex("020000000001c0000201000000000000c0000202")
    assert interpret(arp, 1, 42)["destination_ip"] == "192.0.2.2"


@pytest.mark.parametrize("data", [b"", b"bad", b"\x0a\x0d\x0d\x0a" + b"\0" * 20])
def test_invalid_files(tmp_path, data):
    path = tmp_path / "bad.pcap"
    path.write_bytes(data)
    with pytest.raises(DiagnosticsError):
        analyze(path)


def test_bad_records_and_limits(tmp_path):
    path = pcap(tmp_path / "test.pcap", [frame()])
    path.write_bytes(path.read_bytes()[:-1])
    with pytest.raises(DiagnosticsError, match="incompleto"):
        analyze(path)
    for kwargs in (
        {"count": 0},
        {"count": 10001},
        {"host": "example.test"},
        {"port": -1},
    ):
        with pytest.raises(DiagnosticsError):
            analyze(path, **kwargs)
    assert interpret(b"\0", 0, 1)["malformed"]
    fragmented = bytearray(frame())
    fragmented[20:22] = b"\0\1"
    assert "TCP" not in interpret(bytes(fragmented), 0, len(fragmented))["protocols"]


def test_cli(tmp_path, capsys):
    path = pcap(tmp_path / "test.pcap", [frame()])
    assert main(["packets", "analyze", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["statistics"]["packets"] == 1
    assert main(["packets", "statistics", str(path)]) == 0
    assert "packets" not in json.loads(capsys.readouterr().out)


def test_capture_authorization(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("helper iniciado antes da validação")

    monkeypatch.setattr("netatlas.packets.subprocess.Popen", forbidden)
    with pytest.raises(DiagnosticsError, match="autorização"):
        capture("fake")
    with pytest.raises(DiagnosticsError, match="duração"):
        capture("fake", authorized=True, duration=float("nan"))


def test_capture_helper(monkeypatch):
    from netatlas import packets

    monkeypatch.setattr(packets, "list_interfaces", lambda: [{"name": "lab0"}])
    monkeypatch.setattr(packets.os, "geteuid", lambda: 1000)

    class Helper:
        returncode = 0

        def __init__(self, command, stdout, stderr):
            assert command[:3] == ["tcpdump", "-i", "lab0"]
            packet = frame()
            stdout.write(struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 54, 1))
            stdout.write(struct.pack("<IIII", 1, 0, 54, 54) + packet)

        def poll(self):
            return self.returncode

        def wait(self, timeout):
            return 0

    monkeypatch.setattr(packets.subprocess, "Popen", Helper)
    assert packets.capture("lab0", authorized=True)["statistics"]["packets"] == 1


def test_nonregular_and_oversized(tmp_path):
    import os

    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(DiagnosticsError, match="regular"):
        analyze(fifo)
    path = tmp_path / "large"
    with path.open("wb") as stream:
        stream.truncate(64 * 1024 * 1024 + 1)
    with pytest.raises(DiagnosticsError, match="64 MiB"):
        analyze(path)


@pytest.mark.parametrize("field,value", [(8, 70000), (12, 1), (4, 1000000)])
def test_invalid_record_fields(tmp_path, field, value):
    path = pcap(tmp_path / "test.pcap", [frame()])
    data = bytearray(path.read_bytes())
    struct.pack_into("<I", data, 24 + field, value)
    path.write_bytes(data)
    with pytest.raises(DiagnosticsError, match="inválido"):
        analyze(path)


def test_capture_timeout_cleanup(monkeypatch):
    import subprocess

    from netatlas import packets

    monkeypatch.setattr(packets, "list_interfaces", lambda: [{"name": "lab0"}])
    monkeypatch.setattr(packets.os, "geteuid", lambda: 1000)
    events = []

    class Helper:
        returncode = None

        def __init__(self, command, stdout, stderr):
            stdout.write(struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 54, 1))

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            if self.returncode is None:
                raise subprocess.TimeoutExpired("tcpdump", timeout)

        def terminate(self):
            events.append("terminate")

        def kill(self):
            events.append("kill")
            self.returncode = -15

    monkeypatch.setattr(packets.subprocess, "Popen", Helper)
    assert packets.capture("lab0", authorized=True)["statistics"]["packets"] == 0
    assert events == ["terminate", "kill"]
