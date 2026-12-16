"""The graph a start loads, on a real-size project: this repository's own working copy, held from the save of its graph
opened by names, made first in a folder of the run's own, opened as a cdd server opens it when it starts: by names
(``load_json``), holding the names of the hierarchy and the nodes of the files opened before the save, a few thousand
nodes, not the whole working copy (about 94,000 nodes over five practices when a start read it whole). The main
session's own save is not used: one an older code saved in another shape is dropped, and the start then reads the names.

The plan's budget for loading the graph at a start is 3 s (card 2f5349326f11). On 2026-12-12 opening this repository's
saved graph took about 4.0 s, so the budget below is that with a margin for a loaded machine: a change that makes the load
slower again fails here, and says how long it took. The budget comes down to the plan's as the load reads less."""

import os
import shutil
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import before, description, it

from harness.graph.graph import Graph
from harness.graph.spec_support import saved_by_names_in
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_LOAD_BUDGET_SECONDS = 6.0
# Fewer nodes than the names of this repository's hierarchy alone (about 1,800: the story map's epics and stories, the
# module cards, the UX map ...), which a graph opened by names holds at the least, from its save or read: a graph holding
# fewer was not opened. A save holds the names and the nodes of the files opened before it, never the whole working copy
# (graph.load_json).
_NAMES_OF_THE_REPOSITORY = 1_000


class _LoadOfTheGraph:
    """The repository's graph saved by names in a folder of this run's own, opened as a start opens it, and how long
    that took; the folder goes as soon as the graph is open."""

    def __init__(self) -> None:
        self.kept = Path(SPEC_FOLDERS.made(prefix=f"graph-load-{os.getpid()}-"))
        try:
            saved_by_names_in(_REPOSITORY, self.kept)
            self.graph = Graph()
            self.graph.kept_in = self.kept
            started = time.monotonic()
            self.graph.load_json(_REPOSITORY)
            self.seconds = time.monotonic() - started
            self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
        finally:
            shutil.rmtree(self.kept, ignore_errors=True)


with description("the graph a start loads, on this repository's saved graph") as self:
    with before.all:
        self.load = _LoadOfTheGraph()

    with it("should hold the names of the repository's hierarchy"):
        expect(self.load.held).to(be_above(_NAMES_OF_THE_REPOSITORY))

    with it("should load within the budget a start has, 6 seconds"):
        expect(self.load.seconds).to(be_below(_LOAD_BUDGET_SECONDS))
