"""Typed NanoAgent v0001 interfaces."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    READ_GRAPH = "read_graph"
    RUN_PYTHON = "run_python"
    SUBMIT_CUT = "submit_cut"


class Task(Enum):
    FIND_GLOBAL_MIN_CUT = "find-global-min-cut"


@dataclass
class GraphInput(Output):
    seed: Annotated[int, "Signed 64-bit integer fixture seed."]
    node_count: Annotated[int, "Number of vertices, 40 through 60 inclusive."]
    family: Annotated[str, "One of: planted, disconnected, tied."]


@dataclass
class Edge(Output):
    u: str
    v: str
    weight: int


@dataclass
class GraphOutput(Output):
    nodes: list[str]
    edges: Annotated[list[Edge], "Each undirected edge appears once and has positive integer weight."]


@dataclass
class RunPythonInput(Output):
    task: GraphInput
    code: Annotated[str, "Python program; read the graph with json.load(sys.stdin)."]


@dataclass
class RunPythonOutput(Output):
    exit_code: int
    stdout: str
    stderr: str


@dataclass
class SubmitCutInput(Output):
    task: GraphInput
    side: Annotated[list[str], "The distinct node IDs on one nonempty, proper side of the partition."]


@dataclass
class CutOutput(Output):
    side: list[str]


TOOLS = {
    Tool.READ_GRAPH: (GraphInput, GraphOutput),
    Tool.RUN_PYTHON: (RunPythonInput, RunPythonOutput),
    Tool.SUBMIT_CUT: (SubmitCutInput, CutOutput),
}
TASKS = {Task.FIND_GLOBAL_MIN_CUT: (GraphInput, CutOutput)}
