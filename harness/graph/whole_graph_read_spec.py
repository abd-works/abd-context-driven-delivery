"""A read of the graph as it holds the whole working copy, such as a design canvas comment's answer (#137): a validate
holds the graph's reads for the minutes its worker builds, and the graph changes only once the worker answers, so a
read of a graph that already holds the whole working copy reads it as it is, between a build's changes, without waiting
for another call's build. A graph that does not hold it yet is read whole first, in its turn."""

import threading
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.load_scope import LoadScope
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Long enough that a read waiting for the build is still waiting; a read that does not wait answers well inside it.
WAITED_SECONDS = 0.05


def _graph(folder: Path) -> Graph:
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    return graph


def _read_beside_build(graph: Graph) -> list[str]:
    """Start a read of the graph whole while another call's build holds its reads; what the read answered by the time
    the build has run WAITED_SECONDS."""
    answered: list[str] = []
    reader = threading.Thread(target=lambda: answered.append(graph.reads.read_whole(lambda held: "read")), daemon=True)
    reader.start()
    reader.join(WAITED_SECONDS)
    return answered


with description("a read of the graph as it holds the whole working copy") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.graph = _graph(Path(SPEC_FOLDERS.made()))
        # Another call's build, as a validate's while its worker reads: it holds the graph's reads until it answers.
        self.graph.reads.changing.__enter__()

    with after.each:
        self.graph.reads.changing.__exit__(None, None, None)
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("made while another call's build is running, on a graph that holds the whole working copy"):
        with before.each:
            self.graph.scope = LoadScope(self.graph.scope.folder)

        with it("should read the graph as it is, without waiting for that build"):
            expect(_read_beside_build(self.graph)).to(equal(["read"]))

    with context("made while another call's build is running, on a graph that holds only some files"):
        with before.each:
            self.graph.scope = LoadScope(self.graph.scope.folder, [])

        with it("should wait for that build, since it reads the whole working copy first"):
            expect(_read_beside_build(self.graph)).to(equal([]))
