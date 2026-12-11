"""The worker process that carries out graph builds: ``python -m harness.graph.graph_worker ORDER RESULT CHANGES`` for
one build, or ``python -m harness.graph.graph_worker --kept`` for a worker the server keeps between builds.

It reads the *BuildOrder* in ORDER, imports the modules that register the practices and patterns the order names,
carries the order out on a graph of its own, and writes the graph it built to RESULT; for a refresh of the graph its
last answer held, it also writes what the refresh changed to CHANGES, which is all the server reads back. Its progress
goes to its stdout, one report a line, at most four a second, for the server that started it to pass on.

A kept worker reads one order a line from its stdin, as JSON ``[ORDER, RESULT, CHANGES, ERRORS]``, and ends each with
``KEPT_WORKER_DONE`` and the order's exit code; a failure's traceback goes to ERRORS. It keeps the graph it built: an
order that starts from its own last answer builds on that graph in memory, never reading the answer back from its file,
and a refresh then writes only CHANGES, never the whole graph (#129)."""

from __future__ import annotations

import importlib
import json
import sys
import traceback
from pathlib import Path

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.agent_tools.worker_process import KEPT_WORKER_DONE, KEPT_WORKER_FLAG
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildOrder, BuildStep
from harness.graph.saved_graph import GraphChanges, SavedGraph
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


def _registered(order: BuildOrder) -> None:
    """Import the modules that register the practices and patterns order names."""
    if order.patterns_project is not None:
        # The project's own patterns are imported from its guidelines folder, under a package only this read makes.
        PROJECT_GUIDELINES.of(order.patterns_project).own_classes
    for module in order.modules:
        import_registering_module(module)


def _written_at(file: str, text: str) -> None:
    """Write text, the graph a build answers or what it changed, at file, making its folder first: a temp folder
    clean-up may have removed the graph's answers folder or the build's own folder since the server named the file."""
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    Path(file).write_text(text, encoding="utf-8")


class KeptGraph:
    """The graph a kept worker built last, the saved graph it answered for it, and the answer file that names it."""

    def __init__(self) -> None:
        self._graph: Graph | None = None
        self._built: SavedGraph | None = None
        self._answer = ""

    def carry_out(self, order_file: str, result: str, changes_file: str) -> None:
        """Carry the order out: on the graph held when the order starts from this worker's last answer, writing only
        the changes of a refresh; else on a graph of its own from the order's state, as a one-build worker does."""
        order = BuildOrder.from_text(Path(order_file).read_text(encoding="utf-8"))
        _registered(order)
        if self._holds(order):
            built = self._graph.build.carry_out(order, from_held=True)
            if order.task.step is BuildStep.REFRESH:
                _written_at(changes_file, GraphChanges.between(self._built, built).text)
            else:
                _written_at(result, built.text)
        else:
            self._graph = Graph(order.held_practices())
            built = self._graph.build.carry_out(order)
            _written_at(result, built.text)
            changes = order.changes(built)
            if changes is not None:
                _written_at(changes_file, changes.text)
        self._built, self._answer = built, result

    def _holds(self, order: BuildOrder) -> bool:
        """Whether the order starts from the answer this worker gave last, whose graph it still holds."""
        return self._graph is not None and bool(self._answer) and order.state_file == self._answer


def _failure_written_at(errors: str, failure: str) -> None:
    """Write failure, an order's traceback, at errors; when the write fails for any reason, report the failure as a
    progress line instead, so the worker still says it is done and the server does not wait on it for good."""
    try:
        _written_at(errors, failure)
    except OSError as refused:
        _report_line(f"could not write the order's failure to {errors} ({refused}); the failure: {failure}")


def _serve_kept() -> None:
    """Carry out one order a line from stdin until it closes, keeping the graph built between orders."""
    kept = KeptGraph()
    for line in sys.stdin:
        if not line.strip():
            continue
        order_file, result, changes_file, errors = json.loads(line)
        try:
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
                kept.carry_out(order_file, result, changes_file)
            code = 0
        except Exception:  # noqa: BLE001 - the order's failure goes to its errors file, and the worker serves the next.
            _failure_written_at(errors, traceback.format_exc())
            kept = KeptGraph()
            code = 1
        print(f"{KEPT_WORKER_DONE}{code}", flush=True)


def main(arguments: list[str]) -> None:
    if arguments == [KEPT_WORKER_FLAG]:
        _serve_kept()
        return
    if len(arguments) != 3:
        raise SystemExit("usage: python -m harness.graph.graph_worker ORDER RESULT CHANGES | --kept")
    order = BuildOrder.from_text(Path(arguments[0]).read_text(encoding="utf-8"))
    _registered(order)
    # The build is this process's one call; whoever started the worker reads its progress lines.
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
        built = Graph(order.held_practices()).build.carry_out(order)
    _written_at(arguments[1], built.text)
    changes = order.changes(built)
    if changes is not None:
        _written_at(arguments[2], changes.text)


if __name__ == "__main__":
    main(sys.argv[1:])
