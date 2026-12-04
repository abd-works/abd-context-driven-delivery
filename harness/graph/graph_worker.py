"""The worker process that carries out one graph build: ``python -m harness.graph.graph_worker ORDER RESULT CHANGES``.

It reads the *BuildOrder* in ORDER, imports the modules that register the practices and patterns the order names,
carries the order out on a graph of its own, and writes the graph it built to RESULT; for a refresh of the graph its
last answer held, it also writes what the refresh changed to CHANGES, which is all the server reads back. Its progress goes to its stdout,
one report a line, at most four a second, for the server that started it to pass on."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildOrder
from harness.installation.project_guidelines import PACKAGE_PREFIX, PROJECT_GUIDELINES
from harness.mcp.tool_calls import ThrottledReporter


class ProjectOverlayGone(ModuleNotFoundError):
    """A project overlay the build order names is no longer in the project's guidelines: the cdd server names the
    overlays it loaded when it started, so one renamed or removed since is found only once the server starts again."""

    def __init__(self, module: str) -> None:
        overlay = module.rsplit(".", 1)[-1]
        super().__init__(
            f"the project's overlay {overlay} was renamed or removed since the cdd server started; restart the cdd server "
            "(cdd.restart) so it loads the overlays the project has now",
            name=module,
        )
        self.overlay = overlay


def import_registering_module(module: str) -> None:
    """Import module, which registers the practices or patterns a build order names."""
    try:
        importlib.import_module(module)
    except ModuleNotFoundError as missing:
        unfound = missing.name or ""
        if module.startswith(PACKAGE_PREFIX) and (module == unfound or module.startswith(f"{unfound}.")):
            raise ProjectOverlayGone(module) from missing
        raise


def _report_line(message: str) -> None:
    print(message.replace("\n", " "), flush=True)


def main(arguments: list[str]) -> None:
    if len(arguments) != 3:
        raise SystemExit("usage: python -m harness.graph.graph_worker ORDER RESULT CHANGES")
    order = BuildOrder.from_text(Path(arguments[0]).read_text(encoding="utf-8"))
    if order.patterns_project is not None:
        # The project's own patterns are imported from its guidelines folder, under a package only this read makes.
        PROJECT_GUIDELINES.of(order.patterns_project).own_classes
    for module in order.modules:
        import_registering_module(module)
    # The build is this process's one call; whoever started the worker reads its progress lines.
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
        built = Graph(order.held_practices()).build.carry_out(order)
    Path(arguments[1]).write_text(built.text, encoding="utf-8")
    changes = order.changes(built)
    if changes is not None:
        Path(arguments[2]).write_text(changes.text, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
