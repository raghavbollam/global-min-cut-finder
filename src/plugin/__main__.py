"""MCP server for the global minimum cut finder."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import anyio
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from slimconfig import build_output, output_schema, plain_output

from contract import TOOLS, Tool
from plugin.tools import read_graph, run_python, submit_cut

server = Server("global-min-cut-finder")
WORKSPACE_ENV = "NANOAGENT_WORKSPACE"
IMPLEMENTATIONS = {
    Tool.READ_GRAPH: read_graph,
    Tool.RUN_PYTHON: run_python,
    Tool.SUBMIT_CUT: submit_cut,
}


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name=tool.value,
            inputSchema=output_schema(given),
            outputSchema=output_schema(made),
        )
        for tool, (given, made) in TOOLS.items()
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    tool = Tool(name)
    given, made = TOOLS[tool]
    output = IMPLEMENTATIONS[tool](
        build_output(arguments, given),
        Path(os.environ[WORKSPACE_ENV]),
    )
    if not isinstance(output, made):
        raise TypeError(f"{name} returned {type(output).__name__}, not {made.__name__}")
    return plain_output(output)


def main() -> None:
    if WORKSPACE_ENV not in os.environ:
        raise SystemExit(f"{WORKSPACE_ENV} is not set.")

    async def run() -> None:
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    anyio.run(run)


if __name__ == "__main__":
    main()
