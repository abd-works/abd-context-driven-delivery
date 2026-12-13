"""The graph a start loads, on a real-size project: this repository's own working copy, held from a copy of the main
session's saved graph (about 94,000 nodes over five practices), opened as a cdd server opens it when it starts.

The plan's budget for loading the graph at a start is 3 s (card 2f5349326f11). On 2026-12-12 opening this repository's
saved graph took about 4.0 s, so the budget below is that with a margin for a loaded machine: a change that makes the load
slower again fails here, and says how long it took. The budget comes down to the plan's as the load reads less."""

import os
import shutil
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_SAVED = _REPOSITORY / ".sessions" / "main" / "graph.json"
_LOAD_BUDGET_SECONDS = 6.0
# Fewer nodes than this repository's graph holds by far (about 94,000): a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000


class _LoadOfTheGraph:
    """The repository's saved graph, copied into a folder of this run's own, opened as a start opens it, and how long
    that took. The copy is about 200 MB, so the folder goes as soon as the graph is open."""

    def __init__(self) -> None:
        self.kept = Path(SPEC_FOLDERS.made(prefix=f"graph-load-{os.getpid()}-"))
        try:
            shutil.copyfile(_SAVED, self.kept / "graph.json")
            self.graph = Graph()
            self.graph.kept_in = self.kept
            started = time.monotonic()
            self.graph.reads.open_saved(_REPOSITORY)
            self.seconds = time.monotonic() - started
            self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
        finally:
            shutil.rmtree(self.kept, ignore_errors=True)


with description("the graph a start loads, on this repository's saved graph") as self:
    with before.all:
        self.load = _LoadOfTheGraph()

    with after.all:
        load = getattr(self, "load", None)
        if load is not None:
            load.graph.build.stop_worker()

    with it("should hold the repository's whole graph"):
        expect(self.load.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should load within the budget a start has, 6 seconds"):
        expect(self.load.seconds).to(be_below(_LOAD_BUDGET_SECONDS))
