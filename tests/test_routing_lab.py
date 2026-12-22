"""Check the educational algorithms against one another and known distances."""

import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "routing_lab",
    Path(__file__).resolve().parents[1] / "labs" / "routing_algorithms.py",
)
assert _spec and _spec.loader
lab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lab)


def test_shortest_paths_and_unreachable_vertex():
    graph = {"A": {"B": 2, "C": 8}, "B": {"C": 1}, "C": {}, "D": {}}
    expected = {"A": 0, "B": 2, "C": 3, "D": float("inf")}
    assert lab.dijkstra(graph, "A") == expected
    assert lab.bellman_ford(graph, "A") == expected


def test_negative_edges_and_cycle():
    graph = {"A": {"B": 2, "C": 8}, "B": {"C": -1}, "C": {}}
    assert lab.bellman_ford(graph, "A")["C"] == 1
    with pytest.raises(ValueError, match="não negativos"):
        lab.dijkstra(graph, "A")
    graph["C"]["B"] = -1
    with pytest.raises(ValueError, match="ciclo negativo"):
        lab.bellman_ford(graph, "A")


def test_binary_lab_mask():
    assert lab.binary_network((192, 0, 2, 130), 25) == "192.0.2.128"
    assert lab.binary_network((192, 0, 2, 130), 0) == "0.0.0.0"
    assert lab.binary_network((192, 0, 2, 130), 32) == "192.0.2.130"
