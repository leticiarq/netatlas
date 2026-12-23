"""Read only the current Linux Wi-Fi link; never scan or collect identifiers."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from netatlas.interfaces import DiagnosticsError, _run
from netatlas.monitor_config import interface_name


def channel_for_frequency(frequency_mhz: int) -> int | None:
    """Map common 2.4/5/6 GHz center frequencies; unknown bands stay unknown."""
    if frequency_mhz == 2484:
        return 14
    if 2412 <= frequency_mhz <= 2472 and (frequency_mhz - 2407) % 5 == 0:
        return (frequency_mhz - 2407) // 5
    if 5000 < frequency_mhz <= 5895 and frequency_mhz % 5 == 0:
        return (frequency_mhz - 5000) // 5
    if frequency_mhz == 5935:
        return 2
    if 5955 <= frequency_mhz <= 7115 and (frequency_mhz - 5950) % 5 == 0:
        return (frequency_mhz - 5950) // 5
    return None


def wireless_status(
    interface: str, sysfs: Path = Path("/sys/class/net")
) -> dict[str, Any]:
    """Return whitelisted numeric/link-security fields from iw and wpa_cli."""
    interface_name(interface)
    result: dict[str, Any] = {
        "interface": interface,
        "status": "unavailable",
        "connection": "unknown",
        "signal_dbm": None,
        "frequency_mhz": None,
        "channel": None,
        "nominal_tx_mbps": None,
        "security": {},
        "security_status": "unavailable",
    }
    if not (sysfs / interface / "wireless").is_dir():
        result["status"] = "not_wireless_or_unavailable"
        return result
    try:
        link = _run(["iw", "dev", interface, "link"], timeout=2)
        if link.returncode == 0:
            result["status"] = "available"
            if re.search(r"^\s*Not connected\.", link.stdout, re.MULTILINE):
                result["connection"] = "disconnected"
            elif re.search(r"^\s*Connected to ", link.stdout, re.MULTILINE):
                result["connection"] = "connected"
            patterns = {
                "signal_dbm": (r"^\s*signal: (-?\d+(?:\.\d+)?) dBm", -150, 0),
                "frequency_mhz": (r"^\s*freq: (\d+)", 2000, 75000),
                "nominal_tx_mbps": (
                    r"^\s*tx bitrate: (\d+(?:\.\d+)?) MBit/s",
                    0,
                    100000,
                ),
            }
            for key, (pattern, low, high) in patterns.items():
                match = re.search(pattern, link.stdout, re.MULTILINE)
                if match and low <= float(match[1]) <= high:
                    result[key] = float(match[1])
            if result["frequency_mhz"] is not None:
                result["frequency_mhz"] = int(result["frequency_mhz"])
                result["channel"] = channel_for_frequency(result["frequency_mhz"])
    except DiagnosticsError:
        pass
    try:
        security = _run(["wpa_cli", "-i", interface, "status"], timeout=2)
        if security.returncode == 0:
            allowed = {
                "key_mgmt",
                "pairwise_cipher",
                "group_cipher",
                "wpa_state",
                "pmf",
            }
            for line in security.stdout.splitlines():
                key, separator, value = line.partition("=")
                if (
                    separator
                    and key in allowed
                    and re.fullmatch(r"[A-Za-z0-9_+ /.-]{1,64}", value)
                ):
                    result["security"][key] = value
            if result["security"]:
                result["security_status"] = "available"
    except DiagnosticsError:
        pass
    return result
