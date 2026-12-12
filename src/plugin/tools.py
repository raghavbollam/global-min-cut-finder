"""Graph access, workspace computation, and result persistence."""

import json
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from contract import CutOutput, GraphInput, GraphOutput, RunPythonInput, RunPythonOutput, SubmitCutInput
from verifier.cut import CUT_FILE, validate_side
from verifier.graph import make_graph


def read_graph(given: GraphInput, workspace: Path) -> GraphOutput:
    return make_graph(given)


def run_python(given: RunPythonInput, workspace: Path) -> RunPythonOutput:
    if not given.code.strip():
        raise ValueError("code must not be empty.")
    graph_json = json.dumps(asdict(make_graph(given.task))).encode("utf-8")
    # Run inside the host-provided plugin sandbox. Spill diagnostics to temporary
    # files so the MCP process need not buffer an entire program's output in RAM.
    with tempfile.TemporaryFile(dir=workspace) as out, tempfile.TemporaryFile(dir=workspace) as err:
        try:
            process = subprocess.run(
                [sys.executable, "-I", "-c", given.code],
                input=graph_json,
                cwd=workspace,
                env={},
                stdout=out,
                stderr=err,
                timeout=20,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise ValueError("Python exceeded the 20-second limit.") from error
        out.seek(0)
        err.seek(0)
        return RunPythonOutput(
            process.returncode, out.read(8192).decode("utf-8", "replace"), err.read(8192).decode("utf-8", "replace")
        )


def submit_cut(given: SubmitCutInput, workspace: Path) -> CutOutput:
    validate_side(make_graph(given.task), given.side)
    report = CutOutput(side=given.side)
    # Replace rather than following an existing cut.json left by workspace code.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=workspace, delete=False) as temp:
        json.dump(asdict(report), temp)
        temp.write("\n")
    Path(temp.name).replace(workspace / CUT_FILE)
    return report
