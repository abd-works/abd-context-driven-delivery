"""The nodes a refresh read (``PracticeNodes.nodes_read_now``): found by the files the refresh names, whatever their
number, so the practices that build their nodes from another's, asking about eighteen times a refresh, never walk every
node the practice holds. A refresh naming over 200 files walked every node of the type on each ask, 2.1 to 2.9 s a
refresh on this repository (card 972d1a5df1db)."""

import shutil
from pathlib import Path
from unittest.mock import PropertyMock, patch

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.graph_build import GraphBuild
from harness.graph.load_scope import LoadScope
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# More files than a refresh found file by file before card 972d1a5df1db.
_NAMED = 210
_BESIDE = 40


def _held(graph: Graph, folder: Path, files: list[str]):
    """The Clean Engineering part of graph on folder holding a class and an operation read from each of files."""
    in_graph = graph.practices.named("clean_engineering").reading.in_graph
    in_graph.source_root_path = folder
    for file in files:
        for type, line in (("OoadClass", 1), ("Operation", 2)):
            node = Node(in_graph.practice, NodeIdentity(type=type, node_id=f"{type}:{file}", name=Path(file).stem), Source(file, line, line))
            in_graph.add(node, node.node_id, Location(file, line, line))
    return in_graph


class _CountedWalks:
    """Counts each time every node of a practice is listed, with or without a type."""

    def __init__(self, in_graph) -> None:
        self.walks = 0
        listed = in_graph.nodes

        def nodes(type=None):
            self.walks += 1
            return listed(type)

        in_graph.nodes = nodes


with description("the nodes a refresh read") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="nodes-read-now-"))
        named = [f"named/file_{index}.py" for index in range(_NAMED)]
        beside = [f"beside/file_{index}.py" for index in range(_BESIDE)]
        for file in [*named, *beside]:
            (self.folder / file).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / file).write_text("", encoding="utf-8")
        self.graph = Graph()
        self.in_graph = _held(self.graph, self.folder, [*named, *beside])
        self.named = set(named)
        self.graph.scope = LoadScope(self.folder, [self.folder / file for file in named])
        self.refreshing = patch.object(GraphBuild, "refreshing", new_callable=PropertyMock, return_value=True)
        self.refreshing.start()

    with after.all:
        self.refreshing.stop()
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that names more than 200 files"):
        with it("should answer the nodes of the type asked read from the files it names"):
            found = self.in_graph.nodes_read_now("Operation")
            expect(sorted(node.source.file for node in found)).to(equal(sorted(self.named)))

        with it("should answer every type's nodes in the order the practice holds its types"):
            found = [node.type for node in self.in_graph.nodes_read_now()]
            expect(found).to(equal(["OoadClass"] * _NAMED + ["Operation"] * _NAMED))

        with it("should walk the practice's nodes at most once over many asks"):
            counted = _CountedWalks(self.in_graph)
            for _ in range(6):
                self.in_graph.nodes_read_now("OoadClass")
                self.in_graph.nodes_read_now()
            del self.in_graph.nodes
            expect(counted.walks).to(be_below(2))
