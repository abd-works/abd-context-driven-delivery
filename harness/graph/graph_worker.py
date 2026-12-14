"""The worker process that carries out graph builds: ``python -m harness.graph.graph_worker ORDER RESULT CHANGES`` for
one build, or ``python -m harness.graph.graph_worker --kept`` for a worker the server keeps between builds.

It reads the *BuildOrder* in ORDER, imports the modules that register the practices and patterns the order names,
carries the order out on a graph of its own, and writes the graph it built to RESULT; for a refresh of the graph its
last answer held, it also writes what the refresh changed to CHANGES, which is all the server reads back. Its progress
goes to its stdout, one report a line, at most four a second, for the server that started it to pass on.

A kept worker reads one order a line from its stdin, as JSON ``[ORDER, RESULT, CHANGES, ERRORS]``, and ends each with
``KEPT_WORKER_DONE`` and the order's exit code; a failure's traceback goes to ERRORS, and a write the disk refused for
lack of space ends the order with ``NO_SPACE_EXIT``. It keeps the graph it built: an
order that starts from its own last answer builds on that graph in memory, never reading the answer back from its file,
and a refresh then writes only CHANGES, never the whole graph (#129). A refresh whose order holds the whole graph is
carried out on the graph it holds too, once it has taken what changed since its last answer, so its caches stay as they
were and it still writes only CHANGES (#197). An order that carries the nodes the server's edits changed since the last
answer has them taken first, in place of reading the files those edits wrote (card 0ac705f75cda)."""

from __future__ import annotations

import errno
import gc
import importlib
import json
import queue
import sys
import threading
import traceback
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.agent_tools.worker_process import KEPT_WORKER_DONE, KEPT_WORKER_FLAG
from harness.graph.answered_graph import AnsweredGraph
from harness.graph.graph import Graph
from harness.graph.graph_build import ANSWER_GONE_EXIT, NO_SPACE_EXIT, AnswerGone, BuildOrder, BuildStep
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
# What a kept worker reports as it takes the nodes of the files the server's edits wrote since its last answer.
TAKING_EDITS = "Taking the nodes the graph's edits changed since the worker's last answer"


class KeptGraph:
    """The graph a kept worker built last, as it answered it (*AnsweredGraph*), and the answer file that names it."""

    def __init__(self) -> None:
        self._graph: Graph | None = None
        self._answered: AnsweredGraph | None = None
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
            self._edits_taken(order)
            self._carried_out_held(order, result, changes_file)
        elif (sent := self._changes_since_answer(order)) is not None:
            self.kept_its_graph = True
            report_progress(TAKING_CHANGES)
            self._graph.practices.take(sent)
            # The graph held is the one the order sent now: what the refresh changes is told from it.
            self._answered.changes()
            self._carried_out_held(order, result, changes_file)
        else:
            self._built_anew(order, result, changes_file)
        self._answer = result

    @property
    def last_answer(self) -> SavedGraph | None:
        """The graph as this worker answered it last, written whole; none before its first order."""
        return None if self._answered is None else self._answered.saved

    def save_noted_at(self, note: str) -> None:
        """Write at note what the last order's save of the graph wrote, when it saved it, so the cdd server counts the
        save as its own rather than writing the whole graph again in its interpreter (card cfed10d7d049)."""
        written = self._graph.build.saved_to if self._graph is not None else None
        if written is not None:
            written.written_at(note)

    def _carried_out_held(self, order: BuildOrder, result: str, changes_file: str) -> None:
        """Carry the order out on the graph held, writing what a refresh changed at changes_file, and the whole graph at
        result after any other step, or when the changes cannot say what the graph holds now."""
        self._graph.build.carry_out_held(order)
        changes = self._answered.changes() if order.answers_changes else None
        if changes is not None:
            changes.written_at(changes_file)
            return
        built = SavedGraph.from_graph(self._graph)
        built.written_at(result)
        self._answered = AnsweredGraph(self._graph, built)

    def _built_anew(self, order: BuildOrder, result: str, changes_file: str) -> None:
        """Carry the order out on a graph of its own made from the order's state, writing the graph it built at result,
        and what it changed at changes_file when the order asks for that."""
        if order.state_file and not Path(order.state_file).is_file():
            raise AnswerGone(order.state_file)
        self._graph = Graph(order.held_practices())
        if not order.answers_changes:
            built = self._graph.build.carry_out(order)
            built.written_at(result)
            self._answered = AnsweredGraph(self._graph, built)
            return
        # A refresh is answered from the graph as the order sent it, kept apart from the one the graph holds, whose
        # facts the refresh changes: written from the graph as held, so its edges name their ends by the nodes' own ids,
        # not by a second copy of each decoded from the order's file (card b9425cd866d9).
        self._graph.build.hold_sent(order)
        self._answered = AnsweredGraph(self._graph, SavedGraph.from_graph(self._graph))
        self._edits_taken(order)
        self._carried_out_held(order, result, changes_file)
        if Path(changes_file).is_file():
            self._answered.saved.written_at(result)

    def _edits_taken(self, order: BuildOrder) -> None:
        """Take the nodes the server's graph holds of the files its edits wrote since this worker's last answer, which
        the order carries (*EditedNodes*), in place of reading those files again; the server holds them already, so they
        count as answered, and the rules of the nodes they changed are left to the catch-up, answered with the refresh."""
        edited = order.edited_nodes
        if edited is None:
            return
        report_progress(TAKING_EDITS)
        changes = edited.taken_into(self._graph)
        self._answered.changes()
        edited.left_to_check(self._graph, changes)

    def _holds(self, order: BuildOrder) -> bool:
        """Whether the order starts from the answer this worker gave last, whose graph it still holds."""
        return self._graph is not None and bool(self._answer) and order.state_file == self._answer

    def _changes_since_answer(self, order: BuildOrder) -> GraphChanges | None:
        """What changed since this worker's last answer in the graph a refresh's order holds whole, when the
        graph this worker holds is of the same practices, roots and overlays; none for any other order. The server
        sends the whole graph once something no file read again accounts for changed it, such as a story map write
        recording where a story is drawn; a graph made anew from it here reads every cache cold, and on a large
        repository the TDD overlay alone walked every test file's calls again for most of a minute (#197). An order that
        names the graph's own saved file holds the whole graph as much as one with the graph written in."""
        if self._answered is None or order.task.step is not BuildStep.REFRESH:
            return None
        if order.state_file and not order.names_saved_file:
            return None
        if order.held_keys != sorted(self._graph.practices.held):
            return None
        return GraphChanges.between(self._answered.saved, order.state)


def _failure_written_at(errors: str, failure: str) -> None:
    """Write failure, an order's traceback, at errors; when the write fails for any reason, report the failure as a
    progress line instead, so the worker still says it is done and the server does not wait on it for good."""
    try:
        Path(errors).parent.mkdir(parents=True, exist_ok=True)
        Path(errors).write_text(failure, encoding="utf-8")
    except OSError as refused:
        _report_line(f"could not write the order's failure to {errors} ({refused}); the failure: {failure}")


# How many collections after orders on the graph a kept worker holds pass before a walk of everything it keeps is due.
COLLECTIONS_BETWEEN_WHOLE = 20
# How long a kept worker due to walk everything it keeps waits for its next order before it walks it: an order that
# arrives sooner is carried out first, since the walk of this repository's graph, 2.9 million objects, takes 1.1 s.
IDLE_SECONDS_BEFORE_WHOLE = 0.5
# The most collections a due walk of everything waits for a moment with no order, so the garbage among the frozen
# objects is freed even while orders never stop coming.
MOST_COLLECTIONS_BEFORE_WHOLE = 200
# How many objects the collections after orders on the graph a kept worker holds may freeze, counted since everything it
# keeps was last walked, before a walk of everything is due: a check of one code file on a copy of this repository's
# graph froze about 600,000 objects, 40 to 55 MB, much of it the nodes and rule objects it replaced, and twenty such
# checks between walks held about a gigabyte of garbage frozen (card d2e570a6f3d4). This many is about 100 MB.
FROZEN_GROWTH_BEFORE_WHOLE = 1_000_000
# The collector's generations, which hold only the objects made since the last freeze.
_YOUNG_GENERATIONS = (0, 1, 2)


class CollectedBetweenOrders:
    """While a kept worker serves orders (``with CollectedBetweenOrders() as collection:``), Python's garbage collector
    runs only when the worker asks (``collect``), once it has said an order is done, never while it carries one out. A
    build allocates millions of objects, and each automatic collection walks the hundreds of thousands the graph keeps:
    py-spy on a one-file check found it taking half of the save and the comparison (card 60058fc5eccd). Collected after
    the done line, the garbage goes while the server reads the answer.

    What survives a collection is frozen out of the collections after it (``gc.freeze``), so the collection after an
    order on the graph the worker holds walks only what that order made: walking the six million objects this
    repository's graph keeps took 2.5 s, which the next check waited behind (card 0691998bc64e). Garbage among the frozen
    objects, such as the nodes a refresh replaced, waits for a collection that walks everything (``collect_whole``):
    after an order that made a graph of its own, and once ``COLLECTIONS_BETWEEN_WHOLE`` collections have passed or they
    froze ``FROZEN_GROWTH_BEFORE_WHOLE`` objects (``whole_due``), at the first moment with no order waiting (*OrderLines*), or after ``MOST_COLLECTIONS_BEFORE_WHOLE``
    when none comes. Walked after every 21st order, a catch-up's batches, one behind another, each waited 1.1 s every
    5 to 7 s (card 07bd591e640d). The collector is turned on again as it was when the worker stops."""

    def __init__(self, collector: Any = gc) -> None:
        self._collector = collector
        self._was_on = collector.isenabled()
        self._since_whole = 0
        # How many objects the collections froze since everything kept was last walked, counted as each froze them:
        # counting every frozen object (``get_freeze_count``) walks them all.
        self._frozen_since_whole = 0

    @property
    def whole_due(self) -> bool:
        """Whether enough collections passed, or they froze enough objects, since everything kept was walked that it is
        walked at the next moment with no order."""
        return self._since_whole >= COLLECTIONS_BETWEEN_WHOLE or self._frozen_since_whole >= FROZEN_GROWTH_BEFORE_WHOLE

    def __enter__(self) -> CollectedBetweenOrders:
        self._was_on = self._collector.isenabled()
        self._collector.disable()
        return self

    def __exit__(self, *_exception: object) -> None:
        self._collector.unfreeze()
        if self._was_on:
            self._collector.enable()

    def collect(self, kept_graph: bool) -> None:
        """Collect the garbage of the order just answered, cycles and all: only what is not frozen when the order was
        carried out on the graph the worker held (kept_graph), else everything, then freeze what survives."""
        self._since_whole += 1
        if not kept_graph or self._since_whole >= MOST_COLLECTIONS_BEFORE_WHOLE:
            self.collect_whole()
            return
        collector = self._collector
        collector.collect()
        self._frozen_since_whole += sum(len(collector.get_objects(generation)) for generation in _YOUNG_GENERATIONS)
        collector.freeze()

    def collect_whole(self) -> None:
        """Collect the garbage among everything the worker keeps, frozen objects included, then freeze what survives."""
        collector = self._collector
        collector.unfreeze()
        self._since_whole = 0
        self._frozen_since_whole = 0
        collector.collect()
        collector.freeze()


class OrderLines:
    """The order lines of a kept worker's stdin, read on a thread of their own, so the worker sees whether its next order
    is already waiting: a walk of everything it keeps that is due waits for a moment with none (``next_line``)."""

    def __init__(self, lines: Iterable[str]) -> None:
        # Each line read, then None once stdin closes.
        self._waiting: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._read, args=(lines,), name="graph worker orders", daemon=True).start()

    def next_line(self, collection: CollectedBetweenOrders) -> str | None:
        """The next order line, once it comes; none once stdin closes. When collection is due to walk everything the
        worker keeps and no order arrives within ``IDLE_SECONDS_BEFORE_WHOLE``, it walks it while the worker waits."""
        if collection.whole_due:
            try:
                return self._waiting.get(timeout=IDLE_SECONDS_BEFORE_WHOLE)
            except queue.Empty:
                collection.collect_whole()
        return self._waiting.get()

    def _read(self, lines: Iterable[str]) -> None:
        try:
            for line in lines:
                self._waiting.put(line)
        finally:
            self._waiting.put(None)


def _exit_for(failure: Exception) -> int:
    """The exit code an order that failed with failure is answered with: ``NO_SPACE_EXIT`` when the disk refused a write
    for lack of space, so the server waits for space and tries again (card 7e9689727958), else 1."""
    if isinstance(failure, OSError) and failure.errno == errno.ENOSPC:
        return NO_SPACE_EXIT
    return 1


def _serve_kept() -> None:
    """Carry out one order a line from stdin until it closes, keeping the graph built between orders, and collecting
    garbage only between them (*CollectedBetweenOrders*)."""
    with CollectedBetweenOrders() as collection:
        _serve_orders(collection)


def _serve_orders(collection: CollectedBetweenOrders) -> None:
    kept = KeptGraph()
    lines = OrderLines(sys.stdin)
    while (line := lines.next_line(collection)) is not None:
        if not line.strip():
            continue
        order_file, result, changes_file, errors, saved_note = json.loads(line)
        try:
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
                kept.carry_out(order_file, result, changes_file)
                kept.save_noted_at(saved_note)
            code = 0
        except AnswerGone:
            _failure_written_at(errors, traceback.format_exc())
            kept = KeptGraph()
            code = ANSWER_GONE_EXIT
        except Exception as failure:  # noqa: BLE001 - the order's failure goes to its errors file, and the worker serves the next.
            _failure_written_at(errors, traceback.format_exc())
            kept = KeptGraph()
            code = _exit_for(failure)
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
