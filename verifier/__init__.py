"""NanoAgent verification entry points; no model, solver library, or workspace writes."""

from pathlib import Path

from contract import Task, Tool

from .cut import cut_weight, minimum_weight, read_side, validate_side
from .graph import make_graph, validate_input


def verdict(valid, message, **details):
    return {"valid": valid, "score": float(valid), "message": message, "details": details}


def verify_input(tool, value):
    selected = Tool(tool)
    try:
        if selected is Tool.SUBMIT_CUT:
            validate_side(make_graph(value.task), value.side)
        else:
            validate_input(value if selected is Tool.READ_GRAPH else value.task)
            if selected is Tool.RUN_PYTHON and not value.code.strip():
                raise ValueError("code must not be empty.")
    except ValueError as error:
        return verdict(False, str(error))
    return verdict(True, "Valid tool input.")


def verify_output(tool, input_value, output_value, workspace):
    selected = Tool(tool)
    if selected is Tool.READ_GRAPH:
        valid = output_value == make_graph(input_value)
        return verdict(valid, "Graph matches the fixture." if valid else "Graph differs from the fixture.")
    if selected is Tool.RUN_PYTHON:
        # A nonzero process exit is valid diagnostic output, not a task answer.
        valid = type(output_value.exit_code) is int and all(
            isinstance(s, str) and len(s) <= 8192 for s in (output_value.stdout, output_value.stderr)
        )
        return verdict(valid, "Python diagnostics returned." if valid else "Invalid Python diagnostics.")
    graph = make_graph(input_value.task)
    try:
        valid = (
            validate_side(graph, input_value.side)
            == validate_side(graph, output_value.side)
            == read_side(Path(workspace), graph)
        )
    except (OSError, ValueError) as error:
        return verdict(False, str(error))
    return verdict(valid, "Partition saved." if valid else "Saved and submitted partitions disagree.")


def verify_task(task, arguments, output, reference, workspace):
    if Task(task) is not Task.FIND_GLOBAL_MIN_CUT:
        raise ValueError("Unknown task.")
    graph = make_graph(arguments)
    try:
        side = validate_side(graph, output.side)
        if read_side(Path(workspace), graph) != side:
            return verdict(False, "cut.json does not match the submitted side.")
    except (OSError, ValueError) as error:
        return verdict(False, str(error))
    weight = cut_weight(graph, side)
    optimum = minimum_weight(graph)
    valid = weight == optimum
    return verdict(
        valid,
        "Global minimum cut." if valid else "Valid partition, but not a minimum cut.",
        cut_weight=weight,
        minimum_weight=optimum,
    )
