"""Reproduce the fixture from its input, never from a mutable workspace."""

import hashlib

from contract import Edge, GraphInput, GraphOutput


def validate_input(task: GraphInput) -> None:
    if type(task.seed) is not int or not -(2**63) <= task.seed < 2**63:
        raise ValueError("seed must be a signed 64-bit integer.")
    if type(task.node_count) is not int or not 40 <= task.node_count <= 60:
        raise ValueError("node_count must be an integer from 40 through 60.")
    if task.family not in ("planted", "disconnected", "tied"):
        raise ValueError("family must be planted, disconnected, or tied.")


def make_graph(task: GraphInput) -> GraphOutput:
    validate_input(task)
    nodes = [f"v{i:02d}" for i in range(task.node_count)]

    def draw(label: str) -> int:
        key = f"mincut-v1:{task.seed}:{label}".encode("ascii")
        return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")

    order = sorted(nodes, key=lambda node: draw(f"order:{node}"))
    weights = {}

    def edge(u: str, v: str, weight: int) -> None:
        weights[tuple(sorted((u, v)))] = weight

    if task.family == "tied":
        # Any pair of the three lightest edges separates a minimum-weight arc.
        light = set(sorted(range(len(order)), key=lambda i: draw(f"light:{i}"))[:3])
        base = 1 + draw("base") % 4
        for i, u in enumerate(order):
            edge(u, order[(i + 1) % len(order)], base if i in light else base + 1 + draw(f"w:{i}") % 8)
    else:
        mid = len(order) // 2
        left, right = order[:mid], order[mid:]
        for group in (left, right):
            for i, u in enumerate(group):
                for j in range(i + 1, len(group)):
                    v = group[j]
                    cycle = j == i + 1 or (i == 0 and j == len(group) - 1)
                    if cycle or draw(f"chord:{u}:{v}") % 7 == 0:
                        edge(u, v, 8 + draw(f"weight:{u}:{v}") % 13)
        if task.family == "planted":
            # At most 9 total bridge weight, below the cost of splitting either cycle.
            for i in range(1 + draw("bridges") % 3):
                edge(left[i], right[i], 1 + draw(f"bridge:{i}") % 3)
    return GraphOutput(nodes, [Edge(u, v, w) for (u, v), w in sorted(weights.items())])
