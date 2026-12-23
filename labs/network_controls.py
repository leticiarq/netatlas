"""Finite offline illustrations of VLAN, PAT, access policy and QoS."""

from __future__ import annotations

import json
from collections import deque
from typing import Any


def demonstrate() -> dict[str, Any]:
    """Use synthetic labels only; never configure or communicate with a network."""
    ports = {"staff-a": 10, "staff-b": 10, "guest-a": 20}
    sender = "staff-a"
    broadcast = [
        name for name, vlan in ports.items() if name != sender and vlan == ports[sender]
    ]
    pat = [
        {"inside": "192.0.2.10:5000", "outside": "198.51.100.1:40000"},
        {"inside": "192.0.2.11:5000", "outside": "198.51.100.1:40001"},
    ]
    # A teaching matrix, not a packet filter or a deployed firewall rule set.
    access_matrix = [
        {"source": "staff", "destination": "application", "decision": "allow"},
        {"source": "guest", "destination": "database", "decision": "deny"},
    ]
    queues = {"interactive": deque(range(6)), "bulk": deque(range(6))}
    order = []
    # Finite weighted service: 2 interactive slots, then 1 bulk slot per round.
    while any(queues.values()):
        for name in ("interactive", "interactive", "bulk"):
            if queues[name]:
                order.append({"class": name, "unit": queues[name].popleft()})
    return {
        "vlan_broadcast_recipients": broadcast,
        "pat_examples": pat,
        "access_matrix": access_matrix,
        "qos_service_order": order,
        "note": "Simulação sem rede: priorizar filas não cria capacidade.",
    }


if __name__ == "__main__":
    print(json.dumps(demonstrate(), ensure_ascii=False, indent=2))
