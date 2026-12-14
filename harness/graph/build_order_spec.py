"""A build a worker process carries out saves the graph with the manifest of what it was read from (CDR 0005 §4): the
order the server writes carries the manifest the server made, hashed before the read, so the graph and its manifest
are written together by the worker and the server never serialises the graph."""

import shutil
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.progress import report_progress
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildOrder, BuildStep, BuildTask
from harness.graph.graph_manifest import GraphManifest
from harness.graph.load_scope import LoadScope
from harness.graph.render_stamps import RenderedBy
from harness.graph.graph_sources import GraphSources
from harness.graph.saved_graph import SavedGraph, SavedGraphFile
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _graph_on(folder: Path) -> Graph:
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    return graph


def _order_read_back(graph: Graph) -> BuildOrder:
    """An order to run the graph's rules and save it, as the server writes it for a worker and the worker reads it."""
    order = BuildOrder.from_graph(graph, BuildTask(BuildStep.CHECK, saves=True), SavedGraph.from_graph(graph))
    return BuildOrder.from_text(order.text)


with description("a build order"):

    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "src").mkdir()
        (self.folder / "src" / "cart.py").write_bytes(b"class Cart:\n    pass\n")
        sources = GraphSources(_graph_on(self.folder))
        self.manifest = GraphManifest.made(self.folder, sources.key, sources.files)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with after.each:
        (self.folder / ".context" / "graph.json").unlink(missing_ok=True)

    with context("made for a graph that keeps the manifest of what it read"):

        with before.each:
            graph = _graph_on(self.folder)
            graph.manifest = self.manifest
            self.order = _order_read_back(graph)

        with it("should carry the manifest to the worker"):
            expect(self.order.manifest.record).to(equal(self.manifest.record))

        with context("carried out by a worker's graph that saves it"):

            with before.each:
                _graph_on(self.folder).build.carry_out(self.order)

            with it("should save the graph with that manifest"):
                saved = SavedGraphFile(self.folder, report_progress).read()
                expect(saved.manifest.record).to(equal(self.manifest.record))

        # Card 264a2f807953: a worker's graph stamps no drawing, so its save keeps the render stamps the cdd server saved.
        with context("carried out by a worker's graph that saves it over a graph saved with the stamps of a drawing"):

            with before.each:
                server = _graph_on(self.folder)
                server.manifest = self.manifest
                (self.folder / "ux").mkdir(exist_ok=True)
                self.drawing = (self.folder / "ux" / "cart.drawio").resolve()
                server.render_stamps.write(self.drawing, "<mxfile/>\n", RenderedBy("ux", "mockup"))
                server.save_json()
                self.stamps = server.render_stamps.kept()
                _graph_on(self.folder).build.carry_out(self.order)

            with it("should keep the stamps the file held"):
                expect(SavedGraphFile(self.folder, report_progress).read().rendered.stamps).to(equal(self.stamps))

        # Card 24d58cf0409a: a kept worker saves the graph again and again; one that saved before the cdd server stamped
        # a drawing still leaves the server's newer stamps standing.
        with context("carried out again by a kept worker's graph after the server stamped a drawing and saved"):

            with before.each:
                worker = _graph_on(self.folder)
                worker.build.carry_out(self.order)
                server = _graph_on(self.folder)
                server.manifest = self.manifest
                (self.folder / "ux").mkdir(exist_ok=True)
                server.render_stamps.write((self.folder / "ux" / "checkout.drawio").resolve(), "<mxfile/>\n", RenderedBy("ux", "mockup"))
                server.save_json()
                self.stamps = server.render_stamps.kept()
                worker.build.carry_out(self.order)

            with it("should keep the stamps the server saved"):
                expect(SavedGraphFile(self.folder, report_progress).read().rendered.stamps).to(equal(self.stamps))

    with context("made for a graph that keeps no manifest"):

        with before.each:
            self.order = _order_read_back(_graph_on(self.folder))

        with it("should carry none"):
            expect(self.order.manifest).to(be_none)

        with context("carried out by a worker's graph that saves it"):

            with before.each:
                _graph_on(self.folder).build.carry_out(self.order)

            with it("should save the graph with none, so the next check reads the whole graph again"):
                expect(SavedGraphFile(self.folder, report_progress).read().manifest).to(be_none)


def _root_of(graph: Graph):
    return graph.practices.held["clean_engineering"].reading.in_graph.root


with description("a build order to read the working copy"):

    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "src").mkdir()
        (self.folder / "src" / "cart.py").write_bytes(b"class Cart:\n    def total(self):\n        return 0\n")
        graph = _graph_on(self.folder)
        graph.scope = LoadScope(self.folder)
        order = BuildOrder.from_graph(graph, BuildTask(BuildStep.READ), SavedGraph.from_graph(graph))
        self.worker_graph = _graph_on(self.folder)
        self.built = self.worker_graph.build.carry_out(BuildOrder.from_text(order.text))
        self.server_graph = _graph_on(self.folder)
        self.server_graph.practices.hold(self.built)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("carried out by a worker's graph"):

        with it("should answer the classes it read"):
            names = [node.name for node in self.built.practices["clean_engineering"].nodes]
            expect("Cart" in names).to(equal(True))

        with it("should place no explorer tree, which only the graph that holds its answer shows"):
            expect(_root_of(self.worker_graph).children).to(equal([]))

    with context("whose answer the server's graph holds"):

        with it("should place the explorer tree there"):
            expect(_root_of(self.server_graph).children).not_to(equal([]))
