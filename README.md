# Global Minimum Cut Finder

A `nanoagent.plugin/v0001` task for finding an exact global minimum cut of a
weighted undirected graph. No model or external graph library is used to grade it.

## Tools

| Tool | Purpose |
|---|---|
| `read_graph` | Returns the nodes and edges for a fixture, without changing any files. |
| `run_python` | Runs a Python program with the same graph on stdin (`import json, sys; graph = json.load(sys.stdin)`). Returns its exit code and the first 8 KiB of stdout and stderr. |
| `submit_cut` | Writes the given side to `cut.json` after checking its structure. Does not tell the agent whether it is optimal. |

`find-global-min-cut` is an agent task using these three tools. The agent calls
NanoAgent's own `submit` with the output returned by `submit_cut`.

### Fixtures and task contract

Standard input: `{"seed":5802028,"node_count":50,"family":"planted"}`.
The seed is a signed 64-bit integer and the node count is 40 through 60,
inclusive. To run either edge case, change `family` to `disconnected` or `tied`.
Use an identical input and clean workspace for each paired evaluation trial.

| Family | What varies |
|---|---|
| `planted` | Two connected groups joined by a few light edges; splitting either group's weighted cycle costs more than cutting the bridges. |
| `disconnected` | Two internally connected groups and no bridges. A proper partition with zero crossing weight is optimal. |
| `tied` | A cycle with three equally light minimum-weight edges. Cutting any pair of those edges yields an optimum. |

Each graph has a list of string `nodes` and a list of `edges` with fields
`u`, `v`, `weight`. Edges have positive integer weights and appear once;
there are no loops or parallel edges. A seed determines the vertex ordering
used to build the graph (IDs do not identify their planted group).

`cut.json` has exactly one field, `side`: an unordered list of unique node IDs.
It must contain at least one node and leave at least one node outside. The
final submission and file must name the same side (listing order may differ).

### Verification

The verifier regenerates the graph from the original task input. It sums each
edge whose endpoints lie on opposite sides, computes the global minimum
weight by Stoer-Wagner, and accepts when the two weights agree. It never
compares against a preferred partition. Either side can represent the answer;
two cuts of equal weight need not have the same edges.

## Layout

```text
.
├── nanoagent.yaml
├── contract.py
├── README.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .env
├── src/plugin/
├── tests/
├── ui/
├── product/
└── verifier/
```

`nanoagent.yaml` declares the task and tools; `contract.py` defines their JSON
interfaces. `src/plugin/` contains the MCP server and tool implementations,
`verifier/` the generator, cut oracle, and grading logic, and `tests/` the
independent checks. `product/` and `ui/` supply Rush Lab metadata and rendering.
The `.env` declaration contains no secrets.

## Develop and run

From the repository root with Python 3.12+ and `uv`:

```bash
uv sync --frozen --extra dev
uv run ruff check .
uv run pytest -q
uvx --from "git+https://github.com/RUSH-LAB/nanoagent@189454718dad10404b92147b52dc07b3e6a8e598#subdirectory=nanoagent" \
  nanoagent plugin inspect .
```

In Rush Lab, run `find-global-min-cut` with one of the inputs above. Execute
model-written Python only in a sandboxed Rush Lab/NanoAgent environment: the
tool's time limit and Python isolated mode are not a security sandbox.
