"""The lines a node headed in a markdown file is written on: its heading, the lines under it and every node headed
under it, which a move puts before another heading and a removal takes out, while every node of the file is named at
the lines a read of the file would name it at."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.heading_node_lines import HeadingNodeLines
from harness.graph.node_lines import NodeLines
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL_FILE = "ledger/.context/ledger-model.md"
_MODEL = (
    "# Ledger Model\n"
    "\n"
    "## ChangeLog <<Repository>>\n"
    "\n"
    "The log of every change.\n"
    "\n"
    "+ append(change: NodeChange): NodeChange\n"
    "\n"
    "## FileTexts\n"
    "\n"
    "The texts of files.\n"
    "\n"
    "+ of(path: str): list\n"
)


def _read(root: Path) -> Graph:
    graph = Graph()
    graph.load_files(str(root), ["clean_engineering"], [_MODEL_FILE])
    return graph


def _lines_named(graph: Graph) -> list:
    """Each node of the file the graph holds, by its kind and name, with the lines its source names."""
    nodes = graph.practices.named("clean_engineering").reading.in_graph.nodes()
    return sorted((node.type, node.name, node.source.start_line, node.source.end_line) for node in nodes if node.source is not None and node.source.file == _MODEL_FILE)


def _headings_named(graph: Graph) -> list:
    """The file and each class of it the graph holds, with the lines its source names: what a render written over a
    heading's lines places, the graph taking what it changed in the members apart."""
    return [named for named in _lines_named(graph) if named[0] in ("File", "OoadClass")]


with description("the lines a node headed in a markdown file is written on"):
    # The process's first graph reads the practices' guidance and imports their readers, 60-90 ms the first example
    # paid; read once here, every example's graph reads only its file.
    with before.all:
        first = Path(SPEC_FOLDERS.made())
        (first / "ledger" / ".context").mkdir(parents=True)
        (first / _MODEL_FILE).write_text(_MODEL, encoding="utf-8")
        _read(first)
        shutil.rmtree(first, ignore_errors=True)

    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "ledger" / ".context").mkdir(parents=True)
        self.path = self.root / _MODEL_FILE
        self.path.write_text(_MODEL, encoding="utf-8")
        self.graph = _read(self.root)
        self.nodes = {node.name: node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes() if node.type == "OoadClass"}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of the class that ends the file, with no blank line after it, moved before the class above it"):
        with before.each:
            self.moved = HeadingNodeLines(self.nodes["FileTexts"], self.graph.file_texts).moved_before(self.nodes["ChangeLog"])

        with it("should move"):
            expect(self.moved).to(equal(True))

        with it("should put its heading and the lines under it before the other heading, the file ending on the lines that were above it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal("# Ledger Model\n\n## FileTexts\n\nThe texts of files.\n\n+ of(path: str): list\n\n## ChangeLog <<Repository>>\n\nThe log of every change.\n\n+ append(change: NodeChange): NodeChange\n"))

        with it("should name every node of the file, the module holding them too, at the lines a read of the file names it at"):
            expect(_lines_named(self.graph)).to(equal(_lines_named(_read(self.root))))

    with context("of a class taken out with every node headed under it"):
        with before.each:
            HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts).taken_out_with_under()

        with it("should take out its heading and the lines under it, up to the next heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal("# Ledger Model\n\n## FileTexts\n\nThe texts of files.\n\n+ of(path: str): list\n"))

    with context("of the class that ends the file, taken out"):
        with before.each:
            HeadingNodeLines(self.nodes["FileTexts"], self.graph.file_texts).taken_out_with_under()

        with it("should name every node a read of the file still finds at the lines that read names it at"):
            read = _lines_named(_read(self.root))
            kept = {(kind, name) for kind, name, _, _ in read}
            expect([named for named in _lines_named(self.graph) if named[:2] in kept]).to(equal(read))

    with context("of a class given a new description"):
        with before.each:
            HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts).described("Every change, in order.")

        with it("should write it in place of the paragraph under its heading, its members and the next class as they were"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL.replace("The log of every change.", "Every change, in order.")))

    with context("of a class given no description"):
        with before.each:
            HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts).described("")

        with it("should take the paragraph under its heading out, one blank line left before its members"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL.replace("The log of every change.\n\n", "")))

    with context("of a class rendered again with a line after its last"):
        with before.each:
            node = self.nodes["ChangeLog"]
            lines = NodeLines(node, self.graph.file_texts)
            self.before = lines.text
            lines.rendered_over(self.before, [*self.before, "+ undo(change: NodeChange): bool"])

        with it("should name the class at its lines through the line its render put after them"):
            source = self.nodes["ChangeLog"].source
            expect((source.start_line, source.end_line)).to(equal((3, 2 + len(self.before) + 1)))

    with context("of a class whose heading's lines are rendered again with a line changed"):
        with before.each:
            lines = HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts)
            lines.rendered_over(lines.text, [line.replace("append", "add") for line in lines.text])

        with it("should name the file and each class at the lines a read of the file names them at"):
            expect(_headings_named(self.graph)).to(equal(_headings_named(_read(self.root))))

    with context("of a class whose heading's lines are rendered again with a member after its last, before the blank line ending them"):
        with before.each:
            lines = HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts)
            held = lines.text
            lines.rendered_over(held, [*held[:-1], "+ undo(change: NodeChange): bool", held[-1]])

        with it("should name the file and each class at the lines a read of the file names them at"):
            expect(_headings_named(self.graph)).to(equal(_headings_named(_read(self.root))))

    with context("of a class with a new card put after it"):
        with before.each:
            self.begun = HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts).put_after(["## ChangeJournal", "", "Where each change waits.", ""])

        with it("should put the card after its lines and the blank line ending them, a blank line before the next heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL.replace("## FileTexts", "## ChangeJournal\n\nWhere each change waits.\n\n## FileTexts")))

        with it("should answer the line the new card's heading is on"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[self.begun - 1]).to(equal("## ChangeJournal"))

        with it("should name every node it held before at the lines a read of the file names it at"):
            read = [named for named in _lines_named(_read(self.root)) if named[1] != "ChangeJournal"]
            expect(_lines_named(self.graph)).to(equal(read))

    with context("of the class that ends the file, with a new card put after it"):
        with before.each:
            self.begun = HeadingNodeLines(self.nodes["FileTexts"], self.graph.file_texts).put_after(["## ChangeJournal"])

        with it("should end the file with the card, after a blank line"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL + "\n## ChangeJournal\n"))

        with it("should answer the line the new card's heading is on"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[self.begun - 1]).to(equal("## ChangeJournal"))

    with context("of the class that ends the file, with a node's lines put in under it"):
        with before.each:
            self.begun = HeadingNodeLines(self.nodes["FileTexts"], self.graph.file_texts).put_after_with_under(["### Cache", ""])

        with it("should end the file with the lines, after a blank line"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL + "\n### Cache\n"))

        with it("should answer the line the new node's heading is on"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[self.begun - 1]).to(equal("### Cache"))

        with it("should have the class end on the lines put in under it"):
            expect(self.nodes["FileTexts"].source.end_line).to(equal(len((_MODEL + "\n### Cache\n").splitlines())))

    with context("of a class with a node's lines put in under it, a blank line after its own"):
        with before.each:
            HeadingNodeLines(self.nodes["ChangeLog"], self.graph.file_texts).put_after_with_under(["### Cache"])

        with it("should put the lines after its own, the blank line that ended them after the new lines"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_MODEL.replace("NodeChange\n\n## FileTexts", "NodeChange\n\n### Cache\n\n## FileTexts")))


_MAP_FILE = ".context/story-map.md"
_MAP = (
    "# (E) Shop For Books\n\n## (E) Find Books\n\n### (S) Shopper --> Search Books\n\n"
    "# (E) Buy Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book To Cart\n"
)


def _map_read(root: Path) -> Graph:
    graph = Graph()
    graph.load_files(str(root), ["stories"], [_MAP_FILE])
    return graph


def _map_lines_named(graph: Graph) -> list:
    """Each node of the story map the graph holds, by its kind and name, with the lines its source names."""
    nodes = graph.practices.named("stories").reading.in_graph.nodes()
    return sorted((node.type, node.name, node.source.start_line, node.source.end_line) for node in nodes if node.source is not None and node.source.file == _MAP_FILE)


with description("the lines an epic headed on a story map is written on"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / ".context").mkdir(parents=True)
        self.path = self.root / _MAP_FILE
        self.path.write_text(_MAP, encoding="utf-8")
        self.graph = _map_read(self.root)
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type == "Epic"}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of the epic that ends the file, moved before the epic on the file's first line"):
        with before.each:
            self.moved = HeadingNodeLines(self.nodes["Buy Books"], self.graph.file_texts).moved_before(self.nodes["Shop For Books"])

        with it("should move"):
            expect(self.moved).to(equal(True))

        with it("should put its heading and every node under it first, a blank line before the epic that was first, the file ending on the lines that were above it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(
                "# (E) Buy Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book To Cart\n\n"
                "# (E) Shop For Books\n\n## (E) Find Books\n\n### (S) Shopper --> Search Books\n"
            ))

        with it("should name every node of the map at the lines a read of the file names it at"):
            expect(_map_lines_named(self.graph)).to(equal(_map_lines_named(_map_read(self.root))))


_LISTED = "# (E) Shop For Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n### (S) Shopper --> Empty Cart\n\n## (E) Check Out\n\n### (S) Shopper --> Pay\n\n## (E) Return Books\n\nA month to think it over.\n"


with description("the lines of a story listed on the line after another's, moved under another sub-epic"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / ".context").mkdir(parents=True)
        self.path = self.root / _MAP_FILE
        self.path.write_text(_LISTED, encoding="utf-8")
        self.graph = _map_read(self.root)
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be put on the line after the last story listed there, the blank lines around both lists left"):
        moved = HeadingNodeLines(self.nodes["Empty Cart"], self.graph.file_texts).moved_under(self.nodes["Check Out"])
        expect([moved, self.path.read_text(encoding="utf-8")]).to(equal([True, _LISTED.replace("### (S) Shopper --> Empty Cart\n", "").replace("### (S) Shopper --> Pay\n", "### (S) Shopper --> Pay\n### (S) Shopper --> Empty Cart\n")]))

    with it("should be put apart from what is said under a sub-epic that holds no story"):
        moved = HeadingNodeLines(self.nodes["Add Book"], self.graph.file_texts).moved_under(self.nodes["Return Books"])
        expect([moved, self.path.read_text(encoding="utf-8")]).to(equal([True, _LISTED.replace("### (S) Shopper --> Add Book\n", "") + "\n### (S) Shopper --> Add Book\n"]))
