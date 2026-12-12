"""Cut validation and the independent Stoer-Wagner weight oracle."""

import json
from pathlib import Path

from contract import GraphOutput

CUT_FILE = "cut.json"


def validate_side(graph: GraphOutput, side: list[str]) -> set[str]:
    if not isinstance(side, list) or not all(isinstance(node, str) for node in side):
        raise ValueError("side must be a JSON list of node IDs (strings).")
    chosen = set(side)
    if len(chosen) != len(side):
        raise ValueError("side contains duplicate node IDs.")
    if chosen.difference(graph.nodes):
        raise ValueError("side contains an unknown node ID.")
    if not 0 < len(chosen) < len(graph.nodes):
        raise ValueError("Both sides of the cut must be nonempty.")
    return chosen


def cut_weight(graph: GraphOutput, chosen: set[str]) -> int:
    return sum(e.weight for e in graph.edges if (e.u in chosen) != (e.v in chosen))


def minimum_weight(graph: GraphOutput) -> int:
    """Return only the optimum value: the verifier never chooses a target partition."""
    n = len(graph.nodes)
    if n < 2:
        raise ValueError("A cut requires at least two vertices.")
    index = {node: i for i, node in enumerate(graph.nodes)}
    adj = [[0] * n for _ in range(n)]
    for e in graph.edges:
        i, j = index[e.u], index[e.v]
        adj[i][j] += e.weight
        adj[j][i] += e.weight
    active = list(range(n))
    best = sum(adj[0])  # The singleton {0} is a legal cut.
    while len(active) > 1:
        # Maximum-adjacency phase. The last vertex gives the phase cut; contract
        # it into the penultimate vertex before starting the next phase.
        strength = {v: 0 for v in active}
        prev = active[0]
        while strength:
            curr = max(strength, key=lambda v: strength[v])
            value = strength.pop(curr)
            if not strength:
                best = min(best, value)
                if best == 0:
                    return 0
                active.remove(curr)
                for v in active:
                    if v != prev:
                        adj[prev][v] += adj[curr][v]
                        adj[v][prev] = adj[prev][v]
                break
            for v in strength:
                strength[v] += adj[curr][v]
            prev = curr
    return best


def _cut_object(pairs):
    if len(pairs) != 1 or pairs[0][0] != "side":
        raise ValueError("cut.json must contain exactly one field, side.")
    return dict(pairs)


def read_side(workspace: Path, graph: GraphOutput) -> set[str]:
    path = workspace / CUT_FILE
    if path.is_symlink() or not path.is_file():
        raise ValueError("cut.json must be a regular workspace file.")
    parsed = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_cut_object)
    if not isinstance(parsed, dict) or set(parsed) != {"side"}:
        raise ValueError("cut.json must be a JSON object with a side field.")
    return validate_side(graph, parsed["side"])
