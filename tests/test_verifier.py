import json
from dataclasses import asdict
from itertools import combinations

import pytest

from contract import CutOutput, GraphInput, RunPythonInput, SubmitCutInput, Task, Tool
from plugin.tools import read_graph, run_python, submit_cut
from verifier import verify_input, verify_output, verify_task
from verifier.graph import make_graph

STANDARD = GraphInput(5802028, 50, "planted")


def component(graph, edges):
    neighbors = {v: [] for v in graph.nodes}
    for e in edges:
        neighbors[e.u].append(e.v)
        neighbors[e.v].append(e.u)
    pending = [graph.nodes[0]]
    visited = set(pending)
    while pending:
        for node in neighbors[pending.pop()]:
            if node not in visited:
                visited.add(node)
                pending.append(node)
    return visited


def check_answer(task, side, workspace):
    args = SubmitCutInput(task, list(side))
    assert verify_input(Tool.SUBMIT_CUT.value, args)["valid"]
    output = submit_cut(args, workspace)
    assert verify_output(Tool.SUBMIT_CUT.value, args, output, workspace)["valid"]
    return verify_task(Task.FIND_GLOBAL_MIN_CUT.value, task, output, None, workspace)


@pytest.mark.parametrize("family", ["planted", "disconnected"])
@pytest.mark.parametrize("n,seed", [(40, -(2**63)), (50, 5802028), (60, 2**63 - 1)])
def test_both_sides_of_known_optimum_pass_and_heavier_cut_fails(family, n, seed, tmp_path):
    task = GraphInput(seed, n, family)
    graph = make_graph(task)
    side = component(graph, (e for e in graph.edges if e.weight >= 8))
    # Heavy cycles keep each half intact; any cut splitting one costs >= 16.
    expected = sum(e.weight for e in graph.edges if e.weight < 8)
    assert (expected == 0) if family == "disconnected" else (1 <= expected <= 9)
    for chosen in (side, set(graph.nodes) - side):
        result = check_answer(task, sorted(chosen), tmp_path)
        assert result["valid"]
        assert result["details"] == {"minimum_weight": expected, "cut_weight": expected}
    assert not check_answer(task, graph.nodes[:1], tmp_path)["valid"]


def test_three_distinct_noncomplementary_tied_optima_all_pass(tmp_path):
    task = GraphInput(42, 51, "tied")
    graph = make_graph(task)
    light = min(e.weight for e in graph.edges)
    light_edges = [i for i, e in enumerate(graph.edges) if e.weight == light]
    assert len(light_edges) == 3
    cuts = set()
    for pair in combinations(light_edges, 2):
        side = component(graph, (e for i, e in enumerate(graph.edges) if i not in pair))
        result = check_answer(task, sorted(side), tmp_path)
        assert result["valid"] and result["details"]["minimum_weight"] == 2 * light
        cuts.add(frozenset(side))  # All include node 0, so no two are complements.
    assert len(cuts) == 3


@pytest.mark.parametrize("side", [[], ["v00", "v00"], ["v50"], [True], "v00", make_graph(STANDARD).nodes])
def test_malformed_side_fails_tool_and_final_grader(side, tmp_path):
    args = SubmitCutInput(STANDARD, side)
    assert not verify_input(Tool.SUBMIT_CUT.value, args)["valid"]
    with pytest.raises(ValueError):
        submit_cut(args, tmp_path)
    assert not verify_task(Task.FIND_GLOBAL_MIN_CUT.value, STANDARD, CutOutput(side), None, tmp_path)["valid"]


@pytest.mark.parametrize(
    "artifact",
    [None, "not json", "[]", "{}", '{"side":[],"side":["v00"]}', '{"side":["v00"],"weight":1}', '{"side":["v00"]}'],
)
def test_missing_malformed_or_mismatched_artifact_fails(artifact, tmp_path):
    graph = make_graph(STANDARD)
    side = sorted(component(graph, (e for e in graph.edges if e.weight >= 8)))
    args, output = SubmitCutInput(STANDARD, side), CutOutput(side)
    if artifact is not None:
        (tmp_path / "cut.json").write_text(artifact)
    assert not verify_output(Tool.SUBMIT_CUT.value, args, output, tmp_path)["valid"]
    assert not verify_task(Task.FIND_GLOBAL_MIN_CUT.value, STANDARD, output, None, tmp_path)["valid"]


def test_grader_ignores_vertex_order_and_does_not_trust_workspace_graph(tmp_path):
    graph = make_graph(STANDARD)
    side = sorted(component(graph, (e for e in graph.edges if e.weight >= 8)))
    submit_cut(SubmitCutInput(STANDARD, side), tmp_path)
    (tmp_path / "graph.json").write_text('{"nodes":[],"edges":[]}')
    assert verify_task(Task.FIND_GLOBAL_MIN_CUT.value, STANDARD, CutOutput(side[::-1]), None, tmp_path)["valid"]
    assert not check_answer(STANDARD, ["v00"], tmp_path)["valid"]


def test_read_and_compute_receive_identical_graph(tmp_path):
    task = GraphInput(1, 40, "tied")
    graph = read_graph(task, tmp_path)
    assert not list(tmp_path.iterdir())
    assert verify_output(Tool.READ_GRAPH.value, task, graph, tmp_path)["valid"]
    args = RunPythonInput(task, "import json,sys; print(json.dumps(json.load(sys.stdin)))")
    output = run_python(args, tmp_path)
    assert output.exit_code == 0 and output.stderr == ""
    assert json.loads(output.stdout) == asdict(graph)
    assert verify_output(Tool.RUN_PYTHON.value, args, output, tmp_path)["valid"]
