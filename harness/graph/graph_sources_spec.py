"""What a graph is read from now (CDR 0005 §2): the graph key a saved graph's manifest is compared with, and the
candidate files whose content hashes it keeps, so a change to any file a full read of the graph reads is found."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.graph_manifest import CodeFingerprint
from harness.graph.graph_sources import GraphSources
from harness.graph.saved_graph import SAVED_SHAPE_VERSION
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.patterns  # noqa: F401 - registers the patterns
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


def _folder() -> Path:
    """A working copy of one class, its spec, a model document, and a readme."""
    folder = Path(tempfile.mkdtemp())
    (folder / "src").mkdir()
    (folder / "src" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
    (folder / "src" / "cart_spec.py").write_text("from src.cart import Cart\n", encoding="utf-8")
    (folder / ".context").mkdir()
    (folder / ".context" / "domain-model.md").write_text("# Cart\n", encoding="utf-8")
    (folder / "README.md").write_text("# Shop\n", encoding="utf-8")
    return folder


def _graph_of(key: str, folder: Path) -> Graph:
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == key])
    graph.reads.open(folder)
    return graph


def _named(folder: Path, files: list[Path]) -> list[str]:
    return [path.relative_to(folder).as_posix() for path in files]


with description("the sources of a graph"):

    with before.all:
        # The fingerprint of the code is taken once in a process; take it before the examples time themselves.
        self.folder = _folder()
        GraphSources(_graph_of("clean_engineering", self.folder)).key
        GraphSources(_graph_of("bdd", self.folder)).key
        overlaid = _graph_of("bdd", self.folder)
        overlaid.overlays = ["lern_domain_driven"]
        GraphSources(overlaid).key

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("opened on a folder with Clean Engineering"):

        with before.each:
            self.graph = _graph_of("clean_engineering", self.folder)
            self.sources = GraphSources(self.graph)

        with it("should key Clean Engineering read from the folder"):
            expect(self.sources.key.practices).to(equal({"clean_engineering": self.folder.resolve().as_posix()}))

        with it("should key the shape the graph is saved in"):
            expect(self.sources.key.shape).to(equal(SAVED_SHAPE_VERSION))

        with it("should key the code of the graph, Clean Engineering, and the TDD supplement it holds"):
            practice = self.graph.practices.held["clean_engineering"]
            supplements = self.graph.applied_patterns.supplement_overlays_of([practice])
            code = CodeFingerprint.of_code([practice], [overlay.pattern for overlay in supplements])
            expect(self.sources.key.code).to(equal(code.digest))

        with it("should list every file Clean Engineering reads, its model document among them, once each"):
            expect(_named(self.folder, self.sources.files)).to(equal([".context/domain-model.md", "src/cart.py", "src/cart_spec.py"]))

        with it("should leave out the readme no reading reads"):
            expect(_named(self.folder, self.sources.files)).not_to(contain("README.md"))

    with context("opened on a folder with BDD and the LERN overlay applied"):

        with before.each:
            self.graph = _graph_of("bdd", self.folder)
            self.graph.overlays = ["lern_domain_driven"]
            self.sources = GraphSources(self.graph)

        with it("should key the overlay applied"):
            expect(self.sources.key.overlays).to(equal(self.graph.overlays))

        with it("should list the files the overlay reads besides the practice's, the readme among them"):
            expect(_named(self.folder, self.sources.files)).to(contain("README.md"))

        with it("should key a code fingerprint other than the graph's without the overlay"):
            without = GraphSources(_graph_of("bdd", self.folder))
            expect(self.sources.key.code == without.key.code).to(equal(False))
