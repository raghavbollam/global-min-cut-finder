import itertools
import random

import pytest

from contract import Edge, GraphInput, GraphOutput
from verifier.cut import minimum_weight
from verifier.graph import make_graph, validate_input


def exhaustive_weight(graph):
    # Enumerate partitions directly, fixing the last vertex outside the subset.
    return min(
        sum(e.weight for e in graph.edges if sum(node in side for node in (e.u, e.v)) == 1)
        for size in range(1, len(graph.nodes))
        for side in itertools.combinations(graph.nodes[:-1], size)
    )


def test_stoer_wagner_matches_exhaustive_search_on_every_five_node_topology():
    nodes = list("abcde")
    pairs = list(itertools.combinations(nodes, 2))
    for mask in range(1 << len(pairs)):
        graph = GraphOutput(nodes, [Edge(u, v, 1 + i % 4) for i, (u, v) in enumerate(pairs) if mask & (1 << i)])
        assert minimum_weight(graph) == exhaustive_weight(graph)


def test_stoer_wagner_matches_exhaustive_search_with_varied_integer_weights():
    rng = random.Random(580)
    for n in range(2, 10):
        nodes = [str(i) for i in range(n)]
        for _ in range(12):
            graph = GraphOutput(
                nodes,
                [Edge(u, v, rng.randint(1, 100)) for u, v in itertools.combinations(nodes, 2) if rng.random() < 0.6],
            )
            assert minimum_weight(graph) == exhaustive_weight(graph)


@pytest.mark.parametrize("family", ["planted", "disconnected", "tied"])
@pytest.mark.parametrize("n", [40, 50, 60])
def test_fixture_is_reproducible_simple_and_seed_dependent(family, n):
    args = GraphInput(5802028, n, family)
    graph = make_graph(args)
    assert make_graph(args) == graph
    assert make_graph(GraphInput(-500, n, family)) != graph
    assert len(set(graph.nodes)) == len(graph.nodes) == n
    pairs = {(e.u, e.v) for e in graph.edges}
    assert len(pairs) == len(graph.edges)
    assert all(e.u in graph.nodes and e.v in graph.nodes and e.u < e.v and e.weight > 0 for e in graph.edges)


@pytest.mark.parametrize(
    "args",
    [
        GraphInput(0, 39, "planted"),
        GraphInput(0, 61, "tied"),
        GraphInput(0, 40, "unknown"),
        GraphInput(True, 40, "tied"),
        GraphInput(2**63, 40, "tied"),
        GraphInput(-(2**63) - 1, 40, "tied"),
    ],
)
def test_bad_fixtures_are_rejected(args):
    with pytest.raises(ValueError):
        validate_input(args)
