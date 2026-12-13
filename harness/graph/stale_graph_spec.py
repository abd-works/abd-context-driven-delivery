"""A graph is read whole again, and says why, whenever what it holds cannot be trusted (CDR 0005 §5). A refresh that
fails marks the graph stale: it holds neither the old graph nor the new one for sure, so the next read of it, a load,
a refresh, or a validate holding it whole, rebuilds the whole graph from the working copy and never serves the old or a
partial graph. A load whose saved graph cannot be used reads the working copy and names the reason."""

import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep, BuildTask, GraphBuildFailed
from harness.graph.load_scope import LoadScope
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.saved_graph import SavedGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _FailingRefresh:
    """A graph's build that records each step it is asked to run and fails a refresh, as a worker that exits with an
    error does, until it is told the next refresh works."""

    def __init__(self) -> None:
        self.steps: list[BuildStep] = []
        self.refresh_fails = True
        # The changes counted, each step run counted as one, as a real build changes what the graph holds.
        self.revision = 0

    def changed(self) -> None:
        """What the graph holds changed; a recording build keeps no answer that could stop standing for it."""
        self.revision += 1

    def read_again_after_build(self) -> list[Path]:
        """None: this build lets no other call change the graph while it runs."""
        return []

    def run(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        self.revision += 1
        self.steps.append(task.step)
        if task.step == BuildStep.REFRESH and self.refresh_fails:
            raise GraphBuildFailed(1, "Traceback (most recent call last):\nValueError: the heading cannot be read\n")


def _graph_whose_refresh_failed(folder: Path) -> tuple[Graph, _FailingRefresh]:
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    # As a load leaves it: standing on the whole working copy.
    graph.scope = LoadScope(folder)
    build = graph.build = _FailingRefresh()
    try:
        graph.refresh(["src/cart.py"])
    except GraphBuildFailed:
        pass
    return graph, build


def _reported(read) -> tuple[object, list[str]]:
    """What read answers, with the progress it reported."""
    messages: list[str] = []
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=messages.append)):
        answered = read()
    return answered, messages


with description("a graph whose refresh failed"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="stale-graph-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with the failure passed on"):
        with before.all:
            self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            self.graph.reads.open(self.folder)
            self.graph.build = _FailingRefresh()

        with it("should raise the failure to the caller"):
            expect(lambda: self.graph.refresh(["src/cart.py"])).to(raise_error(GraphBuildFailed))

    with context("as it is left"):
        with before.all:
            self.graph, self.build = _graph_whose_refresh_failed(self.folder)

        with it("should be marked stale, naming the failure"):
            expect(self.graph.reads.stale_because.reason).to(contain("the last refresh failed: the graph build's worker process exited with 1"))

    with context("that is loaded next"):
        with before.all:
            self.graph, self.build = _graph_whose_refresh_failed(self.folder)
            self.loaded, self.messages = _reported(lambda: self.graph.reads.load(False, False))

        with it("should read the whole working copy, never the saved graph"):
            expect(self.build.steps).to(equal([BuildStep.REFRESH, BuildStep.READ]))

        with it("should report that it rebuilds the whole graph, and why"):
            expect(self.messages).to(contain("Rebuilding the whole graph: the last refresh failed: the graph build's worker process exited with 1:"))

        with it("should say why in its answer"):
            expect(self.loaded.rebuilt_because).to(contain("the last refresh failed"))

        with it("should no longer be stale"):
            expect(self.graph.reads.stale_because).to(be_none)

    with context("that is refreshed next"):
        with before.all:
            self.graph, self.build = _graph_whose_refresh_failed(self.folder)
            self.build.refresh_fails = False
            self.refreshed, self.messages = _reported(lambda: self.graph.refresh(["src/till.py"]))

        with it("should read the whole working copy instead of only the files named"):
            expect(self.build.steps).to(equal([BuildStep.REFRESH, BuildStep.READ]))

        with it("should say why in its answer"):
            expect(self.refreshed.rebuilt_because).to(contain("the last refresh failed"))

        with it("should no longer be stale"):
            expect(self.graph.reads.stale_because).to(be_none)

    with context("that a validate asks to hold whole"):
        with before.all:
            self.graph, self.build = _graph_whose_refresh_failed(self.folder)
            _reported(lambda: self.graph.reads.hold_whole())

        with it("should read the whole working copy, though its scope already covered it"):
            expect(self.build.steps).to(equal([BuildStep.REFRESH, BuildStep.READ]))

        with it("should no longer be stale"):
            expect(self.graph.reads.stale_because).to(be_none)


with description("a graph whose refresh worked"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="stale-graph-"))
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.reads.open(self.folder)
        self.build = self.graph.build = _FailingRefresh()
        self.build.refresh_fails = False
        self.graph.refresh(["src/cart.py"])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should not be marked stale"):
        expect(self.graph.reads.stale_because).to(be_none)

    with it("should read only the files named"):
        expect(self.build.steps).to(equal([BuildStep.REFRESH]))


with description("a load whose saved graph cannot be used"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="unsaved-graph-"))
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.reads.open(self.folder)
        self.build = self.graph.build = _FailingRefresh()
        self.loaded, self.messages = _reported(lambda: self.graph.reads.load(False, False))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read the whole working copy"):
        expect(self.build.steps).to(equal([BuildStep.READ]))

    with it("should report that it rebuilds the whole graph, and why"):
        expect(self.messages).to(contain("Rebuilding the whole graph: no graph is saved yet"))

    with it("should say why in its answer"):
        expect(self.loaded.message).to(equal("Loaded the working copies. Rebuilt the whole graph: no graph is saved yet."))


with description("a load asked to read the working copy again"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="forced-graph-"))
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.reads.open(self.folder)
        self.build = self.graph.build = _FailingRefresh()
        self.loaded, self.messages = _reported(lambda: self.graph.reads.load(True, False))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read the whole working copy"):
        expect(self.build.steps).to(equal([BuildStep.READ]))

    with it("should name no reason to rebuild, since the caller asked for it"):
        expect(self.loaded.rebuilt_because).to(equal(""))
