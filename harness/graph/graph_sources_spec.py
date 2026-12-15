"""What a graph is read from now (CDR 0005 §2): the graph key a saved graph's manifest is compared with, and the
candidate files whose content hashes it keeps, so a change to any file a full read of the graph reads is found."""

import shutil
import time
from pathlib import Path

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

import harness.graph.skipped_folders as skipped_folders
from harness.graph.graph import Graph
from harness.graph.graph_sources import GraphSources
from harness.graph.saved_graph import SAVED_SHAPE_VERSION
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.patterns  # noqa: F401 - registers the patterns
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _folder() -> Path:
    """A working copy of one class, its spec, a model document, and a readme."""
    folder = Path(SPEC_FOLDERS.made())
    (folder / "src").mkdir()
    (folder / "src" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
    (folder / "src" / "cart_spec.py").write_text("from src.cart import Cart\n", encoding="utf-8")
    (folder / ".context").mkdir()
    (folder / ".context" / "domain-model.md").write_text("# Cart\n", encoding="utf-8")
    (folder / "README.md").write_text("# Shop\n", encoding="utf-8")
    return folder


# A working copy of modules, each with its card and code files, as many as a spec makes quickly.
_MODULES = 30
_CODE_FILES_IN_A_MODULE = 20

# Listing a working copy of 600 code files again for every practice took 35 to 70 ms when each practice and overlay walked
# it again, and takes under 10 ms from one walk kept between calls (card 2f59d5e59009); the budget leaves a margin for a
# loaded machine.
_LISTED_AGAIN_MS = 25


def _working_copy_of_many_files() -> Path:
    folder = Path(SPEC_FOLDERS.made(prefix="graph-sources-many-"))
    for module in range(_MODULES):
        (folder / f"module{module}" / ".context").mkdir(parents=True)
        (folder / f"module{module}" / ".context" / "module-context.md").write_text("# Module\n", encoding="utf-8")
        for number in range(_CODE_FILES_IN_A_MODULE):
            (folder / f"module{module}" / f"code{number}.py").write_text("x = 1\n", encoding="utf-8")
    return folder


class _CountedWalks:
    """The walks of a working copy's folders a scan makes while it is held, each by the folder it starts from."""

    def __init__(self) -> None:
        self.tops: list[str] = []
        self._walk = skipped_folders.walk

    def __enter__(self) -> "_CountedWalks":
        def counted(top):
            self.tops.append(str(top))
            return self._walk(top)

        skipped_folders.walk = counted
        return self

    def __exit__(self, *raised) -> None:
        skipped_folders.walk = self._walk


def _graph_of(key: str, folder: Path) -> Graph:
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == key])
    graph.reads.open(folder)
    return graph


def _named(folder: Path, files: list[Path]) -> list[str]:
    return [path.relative_to(folder).as_posix() for path in files]


with description("the sources of a graph"):

    with before.all:
        self.folder = _folder()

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

    with context("opened on a working copy of many files with every practice"):

        with before.all:
            self.many = _working_copy_of_many_files()
            self.graph = Graph(PRACTICE_CATALOGUE.create_all())
            self.graph.reads.open(self.many)
            self.listed = GraphSources(self.graph).files

        with after.all:
            shutil.rmtree(self.many, ignore_errors=True)

        with it("should walk the working copy's folders once for every practice and overlay that lists its files"):
            with _CountedWalks() as counted:
                GraphSources(self.graph).files
            expect(len(counted.tops)).to(equal(1))

        with it("should list them again within its budget"):
            started = time.perf_counter()
            GraphSources(self.graph).files
            expect((time.perf_counter() - started) * 1000).to(be_below(_LISTED_AGAIN_MS))
