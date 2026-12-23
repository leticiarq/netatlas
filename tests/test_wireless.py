"""Read-only Linux Wi-Fi command fixtures; never scan or connect."""

import subprocess

import pytest

from netatlas import wireless
from netatlas.interfaces import DiagnosticsError


@pytest.mark.parametrize(
    "frequency,channel",
    [
        (2412, 1),
        (2472, 13),
        (2484, 14),
        (5180, 36),
        (5935, 2),
        (5955, 1),
        (7115, 233),
        (2413, None),
        (900, None),
    ],
)
def test_channels(frequency, channel):
    assert wireless.channel_for_frequency(frequency) == channel


def test_collects_only_link_numbers_and_security(tmp_path, monkeypatch):
    (tmp_path / "wlan0" / "wireless").mkdir(parents=True)
    calls = []

    def run(command, timeout):
        calls.append(command)
        text = (
            "Connected to 02:00:00:00:00:01\n\tSSID: PRIVATE_SSID\n"
            "\tsignal: -57 dBm\n\tfreq: 5180\n\ttx bitrate: 433.3 MBit/s\n"
        )
        if command[0] == "wpa_cli":
            text = (
                "ssid=PRIVATE_SSID\nbssid=02:00:00:00:00:01\n"
                "key_mgmt=SAE\npairwise_cipher=CCMP\nwpa_state=COMPLETED\npsk=PRIVATE_VALUE"
            )
        return subprocess.CompletedProcess(command, 0, text, "")

    monkeypatch.setattr(wireless, "_run", run)
    result = wireless.wireless_status("wlan0", tmp_path)
    assert result["signal_dbm"] == -57
    assert result["channel"] == 36
    assert result["nominal_tx_mbps"] == 433.3
    assert result["security"]["key_mgmt"] == "SAE"
    assert "PRIVATE" not in str(result)
    assert calls == [
        ["iw", "dev", "wlan0", "link"],
        ["wpa_cli", "-i", "wlan0", "status"],
    ]


def test_disconnected_missing_and_unavailable_tools(tmp_path, monkeypatch):
    assert (
        wireless.wireless_status("eth0", tmp_path)["status"]
        == "not_wireless_or_unavailable"
    )
    (tmp_path / "wlan0" / "wireless").mkdir(parents=True)
    monkeypatch.setattr(
        wireless,
        "_run",
        lambda command, **kw: subprocess.CompletedProcess(
            command, 0, "Not connected.", ""
        ),
    )
    result = wireless.wireless_status("wlan0", tmp_path)
    assert result["connection"] == "disconnected"
    assert result["security_status"] == "unavailable"

    def unavailable(*args, **kwargs):
        raise DiagnosticsError("tool unavailable")

    monkeypatch.setattr(wireless, "_run", unavailable)
    assert wireless.wireless_status("wlan0", tmp_path)["status"] == "unavailable"
    with pytest.raises(DiagnosticsError):
        wireless.wireless_status("-bad", tmp_path)
