"""The worker process that carries out graph builds: ``python -m harness.graph.graph_worker ORDER RESULT CHANGES`` for
one build, or ``python -m harness.graph.graph_worker --kept`` for a worker the server keeps between builds.

It reads the *BuildOrder* in ORDER, imports the modules that register the practices and patterns the order names,
carries the order out on a graph of its own, and writes the graph it built to RESULT; for a refresh of the graph its
last answer held, it also writes what the refresh changed to CHANGES, which is all the server reads back. Its progress
goes to its stdout, one report a line, at most four a second, for the server that started it to pass on.

A kept worker reads one order a line from its stdin, as JSON ``[ORDER, RESULT, CHANGES, ERRORS]``, and ends each with
``KEPT_WORKER_DONE`` and the order's exit code; a failure's traceback goes to ERRORS. It keeps the graph it built: an
order that starts from its own last answer builds on that graph in memory, never reading the answer back from its file,
and a refresh then writes only CHANGES, never the whole graph (#129). A refresh whose order holds the whole graph is
carried out on the graph it holds too, once it has taken what changed since its last answer, so its caches stay as they
were and it still writes only CHANGES (#197)."""

from __future__ import annotations

import gc
import importlib
import json
import sys
import traceback
from pathlib import Path

from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.agent_tools.worker_process import KEPT_WORKER_DONE, KEPT_WORKER_FLAG
from harness.graph.graph import Graph
from harness.graph.graph_build import ANSWER_GONE_EXIT, AnswerGone, BuildOrder, BuildStep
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


# What a kept worker reports as it takes a graph the server sent whole as the changes since its last answer.
TAKING_CHANGES = "Taking the graph's changes since the worker's last answer"


class KeptGraph:
    """The graph a kept worker built last, the saved graph it answered for it, and the answer file that names it."""

    def __init__(self) -> None:
        self._graph: Graph | None = None
        self._built: SavedGraph | None = None
        self._answer = ""
        # Whether the last order was carried out on the graph held before it, not on a graph made of its own.
        self.kept_its_graph = False

    def carry_out(self, order_file: str, result: str, changes_file: str) -> None:
        """Carry the order out: on the graph held when the order starts from this worker's last answer, writing only
        the changes of a refresh; on the graph held too for a refresh whose order holds the whole graph, once it has
        taken what changed since its last answer (``_changes_since_answer``); else on a graph of its own from the
        order's state, as a one-build worker does."""
        order = BuildOrder.from_text(Path(order_file).read_text(encoding="utf-8"))
        _registered(order)
        self.kept_its_graph = self._holds(order)
        if self.kept_its_graph:
            built = self._graph.build.carry_out(order, from_held=True, kept=self._built)
            if order.task.step is BuildStep.REFRESH:
                GraphChanges.between(self._built, built).written_at(changes_file)
            else:
                built.written_at(result)
        elif (sent := self._changes_since_answer(order)) is not None:
            self.kept_its_graph = True
            built = self._refreshed_after_taking(order, *sent)
            GraphChanges.between(sent[0], built).written_at(changes_file)
        else:
            built = self._built_anew(order, result, changes_file)
        self._built, self._answer = built, result

    def _built_anew(self, order: BuildOrder, result: str, changes_file: str) -> SavedGraph:
        """Carry the order out on a graph of its own made from the order's state, writing the graph it built at result,
        and what it changed at changes_file when the order asks for that."""
        if order.state_file and not Path(order.state_file).is_file():
            raise AnswerGone(order.state_file)
        self._graph = Graph(order.held_practices())
        # A refresh is answered from the graph as the order sent it, so what it left as it was is that graph's and only
        # what it changed is written again and compared (*SavedGraph* ``after_refresh``), as on a graph the worker held:
        # writing out the whole graph and comparing every node and edge took about 2 s of the first check after a start.
        kept = order.state if order.answers_changes else None
        built = self._graph.build.carry_out(order, kept=kept)
        built.written_at(result)
        if kept is not None:
            changes = GraphChanges.between(kept, built)
            if changes is not None:
                changes.written_at(changes_file)
        return built

    def _holds(self, order: BuildOrder) -> bool:
        """Whether the order starts from the answer this worker gave last, whose graph it still holds."""
        return self._graph is not None and bool(self._answer) and order.state_file == self._answer

    def _changes_since_answer(self, order: BuildOrder) -> tuple[SavedGraph, GraphChanges] | None:
        """The graph a refresh's order holds whole, and what changed in it since this worker's last answer, when the
        graph this worker holds is of the same practices, roots and overlays; none for any other order. The server
        sends the whole graph once something no file read again accounts for changed it, such as a story map write
        recording where a story is drawn; a graph made anew from it here reads every cache cold, and on a large
        repository the TDD overlay alone walked every test file's calls again for most of a minute (#197). An order that
        names the graph's own saved file holds the whole graph as much as one with the graph written in."""
        if self._graph is None or self._built is None or order.task.step is not BuildStep.REFRESH:
            return None
        if order.state_file and not order.names_saved_file:
            return None
        if order.held_keys != sorted(self._graph.practices.held):
            return None
        state = order.state
        changes = GraphChanges.between(self._built, state)
        return None if changes is None else (state, changes)

    def _refreshed_after_taking(self, order: BuildOrder, state: SavedGraph, changes: GraphChanges) -> SavedGraph:
        """Take changes, so the graph held is the state the order sent, then carry the refresh out on it, answering
        what it left as it was as state holds it."""
        report_progress(TAKING_CHANGES)
        self._graph.practices.take(changes)
        return self._graph.build.carry_out(order, from_held=True, kept=state)


def _failure_written_at(errors: str, failure: str) -> None:
    """Write failure, an order's traceback, at errors; when the write fails for any reason, report the failure as a
    progress line instead, so the worker still says it is done and the server does not wait on it for good."""
    try:
        Path(errors).parent.mkdir(parents=True, exist_ok=True)
        Path(errors).write_text(failure, encoding="utf-8")
    except OSError as refused:
        _report_line(f"could not write the order's failure to {errors} ({refused}); the failure: {failure}")


# How many collections after orders on the graph a kept worker holds pass between two that walk everything it keeps.
COLLECTIONS_BETWEEN_WHOLE = 20


class CollectedBetweenOrders:
    """While a kept worker serves orders (``with CollectedBetweenOrders() as collection:``), Python's garbage collector
    runs only when the worker asks (``collect``), once it has said an order is done, never while it carries one out. A
    build allocates millions of objects, and each automatic collection walks the hundreds of thousands the graph keeps:
    py-spy on a one-file check found it taking half of the save and the comparison (card 60058fc5eccd). Collected after
    the done line, the garbage goes while the server reads the answer.

    What survives a collection is frozen out of the collections after it (``gc.freeze``), so the collection after an
    order on the graph the worker holds walks only what that order made: walking the six million objects this
    repository's graph keeps took 2.5 s, which the next check waited behind (card 0691998bc64e). Garbage among the frozen
    objects, such as the nodes a refresh replaced, waits for a collection that walks everything: after an order that
    made a graph of its own, and every ``COLLECTIONS_BETWEEN_WHOLE`` collections. The collector is turned on again as it
    was when the worker stops."""

    def __init__(self) -> None:
        self._was_on = gc.isenabled()
        self._since_whole = 0

    def __enter__(self) -> CollectedBetweenOrders:
        self._was_on = gc.isenabled()
        gc.disable()
        return self

    def __exit__(self, *_exception: object) -> None:
        gc.unfreeze()
        if self._was_on:
            gc.enable()

    def collect(self, kept_graph: bool) -> None:
        """Collect the garbage of the order just answered, cycles and all: only what is not frozen when the order was
        carried out on the graph the worker held (kept_graph), else everything, then freeze what survives."""
        self._since_whole += 1
        if not kept_graph or self._since_whole > COLLECTIONS_BETWEEN_WHOLE:
            gc.unfreeze()
            self._since_whole = 0
        gc.collect()
        gc.freeze()


def _serve_kept() -> None:
    """Carry out one order a line from stdin until it closes, keeping the graph built between orders, and collecting
    garbage only between them (*CollectedBetweenOrders*)."""
    with CollectedBetweenOrders() as collection:
        _serve_orders(collection)


def _serve_orders(collection: CollectedBetweenOrders) -> None:
    kept = KeptGraph()
    for line in sys.stdin:
        if not line.strip():
            continue
        order_file, result, changes_file, errors = json.loads(line)
        try:
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
                kept.carry_out(order_file, result, changes_file)
            code = 0
        except AnswerGone:
            _failure_written_at(errors, traceback.format_exc())
            kept = KeptGraph()
            code = ANSWER_GONE_EXIT
        except Exception:  # noqa: BLE001 - the order's failure goes to its errors file, and the worker serves the next.
            _failure_written_at(errors, traceback.format_exc())
            kept = KeptGraph()
            code = 1
        print(f"{KEPT_WORKER_DONE}{code}", flush=True)
        collection.collect(kept_graph=code == 0 and kept.kept_its_graph)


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
    built.written_at(arguments[1])
    changes = order.changes(built)
    if changes is not None:
        changes.written_at(arguments[2])


if __name__ == "__main__":
    main(sys.argv[1:])
