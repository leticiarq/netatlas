"""Synthetic shortest-path and binary masking demonstrations; no network I/O."""

from __future__ import annotations

import heapq
from math import inf

type Graph = dict[str, dict[str, int]]


def dijkstra(graph: Graph, source: str) -> dict[str, float]:
    """Calculate distances with nonnegative weights in a small explicit graph."""
    if source not in graph or any(
        target not in graph or weight < 0
        for links in graph.values()
        for target, weight in links.items()
    ):
        raise ValueError("grafo deve incluir origem, destinos e pesos não negativos")
    distances = dict.fromkeys(graph, inf)
    distances[source] = 0
    queue = [(0, source)]
    while queue:
        distance, node = heapq.heappop(queue)
        if distance != distances[node]:
            continue
        for target, weight in graph[node].items():
            candidate = distance + weight
            if candidate < distances[target]:
                distances[target] = candidate
                heapq.heappush(queue, (candidate, target))
    return distances


def bellman_ford(graph: Graph, source: str) -> dict[str, float]:
    """Relax edges and detect negative cycles reachable from the source."""
    if source not in graph or any(
        target not in graph for links in graph.values() for target in links
    ):
        raise ValueError("grafo deve incluir origem e todos os destinos")
    distances = dict.fromkeys(graph, inf)
    distances[source] = 0
    edges = [
        (node, target, weight)
        for node, links in graph.items()
        for target, weight in links.items()
    ]
    for _ in range(len(graph) - 1):
        changed = False
        for node, target, weight in edges:
            if distances[node] + weight < distances[target]:
                distances[target] = distances[node] + weight
                changed = True
        if not changed:
            break
    if any(
        distances[node] + weight < distances[target] for node, target, weight in edges
    ):
        raise ValueError("ciclo negativo alcançável")
    return distances


def binary_network(octets: tuple[int, int, int, int], prefix: int) -> str:
    """Demonstrate IPv4 bitwise masking without using the product implementation."""
    if not 0 <= prefix <= 32 or any(not 0 <= octet <= 255 for octet in octets):
        raise ValueError("octetos e prefixo IPv4 inválidos")
    value = 0
    for octet in octets:
        value = (value << 8) | octet
    mask = ((1 << 32) - 1) ^ ((1 << (32 - prefix)) - 1)
    network = value & mask
    return ".".join(str((network >> shift) & 255) for shift in (24, 16, 8, 0))


def main() -> None:
    """Compare shortest paths and show a synthetic IPv4 AND calculation."""
    graph = {
        "A": {"B": 2, "C": 8},
        "B": {"A": 2, "C": 1},
        "C": {"A": 8, "B": 1},
        "isolado": {},
    }
    print("Dijkstra:", dijkstra(graph, "A"))
    print("Bellman-Ford:", bellman_ford(graph, "A"))
    print("192.0.2.130 AND /25:", binary_network((192, 0, 2, 130), 25))


if __name__ == "__main__":
    main()
