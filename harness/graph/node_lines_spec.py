"""The lines one node of the graph is written on in its file: written over, taken out, moved, or lines put in after
them, changing only those lines of the file, while every other node of the file is named at the lines a read of the
file would name it at."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.graph import Graph
from harness.graph.location import Location
from harness.graph.node_lines import LinesNotHeld, NodeLines
from harness.graph.saved_graph import WRITTEN_IN_FACT
from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "board/.context/story-map.md"
_STORY_MAP = (
    "# Story Map — Board\n"
    "\n"
    "# (E) Move Work On Board\n"
    "\n"
    "## (E) Display Board\n"
    "\n"
    "### (S) Person --> Open Board\n"
    "\n"
    "### (S) Board Pane --> Draw Columns\n"
    "\n"
    "### (S) Person --> Close Board\n"
)


def _starts(stories) -> dict:
    """The line each node of the file starts on, by its name."""
    return {node.name: node.source.start_line for node in stories.nodes() if node.type != "File"}


with description("the lines a node of the graph is written on"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        self.path = self.root / _MAP_FILE
        self.path.write_text(_STORY_MAP, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.stories = self.graph.practices.named("stories").reading.in_graph
        self.nodes = {node.name: node for node in self.stories.nodes()}
        self.lines = {name: NodeLines(node, self.graph.file_texts) for name, node in self.nodes.items()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be the lines its source names"):
        expect(self.lines["Draw Columns"].text).to(equal(["### (S) Board Pane --> Draw Columns"]))

    with context("written over with more lines than it had"):
        with before.each:
            self.lines["Open Board"].write_over(["### (S) Person --> Open The Board", "", "It opens."])

        with it("should change only its lines in the file"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> Open Board\n", "### (S) Person --> Open The Board\n\nIt opens.\n")))

        with it("should keep it on its first line"):
            expect(self.nodes["Open Board"].source.start_line).to(equal(7))

        with it("should move every node below it down by the lines added"):
            expect(_starts(self.stories)).to(equal({"Move Work On Board": 3, "Display Board": 5, "Open Board": 7, "Draw Columns": 11, "Close Board": 13}))

        with it("should keep the file's heading sections as the file now reads"):
            sections = self.stories.file_node(_MAP_FILE).data["sections"]
            expect([section[1] for section in sections]).to(equal([1, 3, 5, 7, 11, 13]))

    # Issue #197: a story map write moved the heading a story below its edit is written under before the edit's change on
    # the graph was counted as made by the file, so the worker's last answer no longer stood for the graph and the next
    # refresh sent the worker the whole graph.
    with context("written over above a story headed in the same file, after the graph's worker answered"):
        with before.each:
            self.nodes["Close Board"].set_fact(HEADED_IN_FACT, [[_MAP_FILE, 13]])
            self.answer = self.root / "answer-1.json"
            self.answer.write_text("{}", encoding="utf-8")
            self.graph.build._answer.keep(self.answer)
            self.lines["Open Board"].write_over(["### (S) Person --> Open The Board", "", "It opens."])

        with it("should leave the worker's answer standing for the graph once the file is read again"):
            expect(self.graph.build._answer.file_with_edits).to(equal((self.answer, [self.path.resolve()])))

    with context("taken out"):
        with before.each:
            self.lines["Draw Columns"].take_out()

        with it("should take only its lines out of the file"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Board Pane --> Draw Columns\n", "")))

        with it("should move every node below it up"):
            expect(self.nodes["Close Board"].source.start_line).to(equal(10))

    # Card 6cbc4231c3a7: an example's row its writer could not find gave the span (0, 0), and taking it out wrote the
    # whole file into the middle of itself, since line 0 cut the file one line short of its end and kept it all again.
    with context("taken out at a span that holds no line of the file"):
        with before.each:
            self.refused = None
            try:
                NodeLines(self.nodes["Draw Columns"], self.graph.file_texts, Location(_MAP_FILE, 0, 0)).take_out()
            except LinesNotHeld as refusal:
                self.refused = str(refusal)

        with it("should refuse, naming the node, its file and the span"):
            expect(self.refused).to(equal(f"no line of {_MAP_FILE} holds Draw Columns: its lines 0 to 0 are not lines of the file, so nothing is written"))

        with it("should leave the file as it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP))

    with context("written over at a span that runs past the file's last line"):
        with before.each:
            self.refused = None
            try:
                NodeLines(self.nodes["Draw Columns"], self.graph.file_texts, Location(_MAP_FILE, 11, 40)).write_over(["### (S) Board Pane --> Draw Lanes"])
            except LinesNotHeld as refusal:
                self.refused = str(refusal)

        with it("should refuse, naming the node, its file and the span"):
            expect(self.refused).to(equal(f"no line of {_MAP_FILE} holds Draw Columns: its lines 11 to 40 are not lines of the file, so nothing is written"))

        with it("should leave the file as it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP))

    with context("taken out above a heading a fact of its practice keeps"):
        with before.each:
            # A heading a story is written under in the file, as Stories keeps one for a story test's story call.
            self.nodes["Close Board"].set_fact("headed_in", [[_MAP_FILE, 11], ["board/other.md", 11]])
            self.lines["Draw Columns"].take_out()

        with it("should move that heading up with the lines below, leaving headings in other files as they were"):
            expect(self.nodes["Close Board"].get_fact("headed_in")).to(equal([[_MAP_FILE, 10], ["board/other.md", 11]]))

    with context("taken out at the foot of a place another node is written at in the file"):
        with before.each:
            # A place another format writes a node at, such as the card a model document gives a class, ending on the
            # story taken out.
            self.nodes["Move Work On Board"].data[WRITTEN_IN_FACT] = {"markdown": [_MAP_FILE, 3, 9]}
            self.lines["Draw Columns"].take_out()

        with it("should end that place on the line above the lines taken out"):
            expect(self.nodes["Move Work On Board"].data[WRITTEN_IN_FACT]["markdown"]).to(equal([_MAP_FILE, 3, 8]))

    with context("moved before a node above it"):
        with before.each:
            self.lines["Close Board"].move_before(self.lines["Open Board"])

        with it("should put its block of lines just before the other's"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[6:]).to(equal(["### (S) Person --> Close Board", "### (S) Person --> Open Board", "", "### (S) Board Pane --> Draw Columns", ""]))

        with it("should name each node at the line it moved to"):
            expect(_starts(self.stories)).to(equal({"Move Work On Board": 3, "Display Board": 5, "Close Board": 7, "Open Board": 8, "Draw Columns": 10}))

    with context("rendered again with its last story moved before its first, the blank line between them written apart"):
        with before.each:
            # The sub-epic's lines down to its last story, as a render of the sub-epic writes them.
            lines = NodeLines(self.nodes["Display Board"], self.graph.file_texts, Location(_MAP_FILE, 5, 11))
            before = lines.text
            self.written = lines.rendered_over(before, [*before[:2], before[6], "", *before[2:5]])

        with it("should write the file as the render gives it"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[4:]).to(equal(["## (E) Display Board", "", "### (S) Person --> Close Board", "", "### (S) Person --> Open Board", "", "### (S) Board Pane --> Draw Columns"]))

        with it("should name each story at the line it moved to"):
            expect(_starts(self.stories)).to(equal({"Move Work On Board": 3, "Display Board": 5, "Close Board": 7, "Open Board": 9, "Draw Columns": 11}))

    with context("that another node puts lines in after"):
        with before.each:
            self.lines["Draw Columns"].put_after(self.lines["Open Board"], ["", "Opening shows the columns."])

        with it("should put the lines just after the other's"):
            expect(self.path.read_text(encoding="utf-8").splitlines()[6:9]).to(equal(["### (S) Person --> Open Board", "", "Opening shows the columns."]))

    # Card 9b99bbcde8f2: the lines between the two changes were written as changed with them, so the story between kept the
    # line it had, and the next edit of it was refused.
    with context("whose whole file is written again with a line put in above a story and another taken out below it"):
        with before.each:
            held = self.graph.file_texts.of(self.path)
            self.text = "".join([*held[:7], f"It opens.{self.graph.file_texts.new_line(self.path)}", *held[7:9], *held[10:]])
            self.written, write = [], self.graph.file_texts.write
            with patch.object(self.graph.file_texts, "write", lambda path, lines: (self.written.append(Path(path).resolve()), write(path, lines))):
                self.lines["Display Board"].rewrite_file(self.text)

        with it("should name the story between the two at the line it moved to"):
            expect(_starts(self.stories)).to(equal({"Move Work On Board": 3, "Display Board": 5, "Open Board": 7, "Draw Columns": 10, "Close Board": 11}))

        with it("should end the last story on the file's last line"):
            expect(self.nodes["Close Board"].source.end_line).to(equal(len(self.path.read_text(encoding="utf-8").splitlines())))

        with it("should write the file once"):
            expect((self.written, self.path.read_bytes().decode("utf-8"))).to(equal(([self.path.resolve()], self.text)))


# Seed: the Ordering part of the trip example's bookshop code, which Clean Engineering reads as classes and DDD as an
# aggregate's building blocks, each practice holding its own nodes of the one file.
_ORDER_CODE = "ordering/order/order.py"
_BOOKSHOP = (Path(__file__).resolve().parents[2] / "cdd_guidance/practices/ddd/model/_examples/trip/bookshop.py").read_text(encoding="utf-8")


def _start_of(graph: Graph, practice: str, name: str) -> int:
    return next(node.source.start_line for node in graph.practices.named(practice).reading.in_graph.nodes() if node.name == name and node.source is not None and node.source.file == _ORDER_CODE)


with description("the lines a node is written on in a code file another practice reads too"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "ordering" / "order").mkdir(parents=True)
        (self.root / "ordering" / ".context").mkdir(parents=True)
        (self.root / _ORDER_CODE).write_text(_BOOKSHOP[:_BOOKSHOP.index("# === Catalog")], encoding="utf-8")
        (self.root / "ordering" / ".context" / "bounded-context.md").write_text("# Ordering\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering", "ddd"], [_ORDER_CODE, "ordering/.context/bounded-context.md"])
        self.order_line_was = _start_of(self.graph, "clean_engineering", "OrderLine")
        self.order_was = _start_of(self.graph, "clean_engineering", "Order")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("written over by one practice with a line fewer"):
        with before.all:
            # The other practice's node of the whole file, as a practice that keeps one for a file it reads holds it.
            self.graph.practices.named("clean_engineering").reading.in_graph.add_file(FILE_NODE_TYPE, _ORDER_CODE)
            repository = next(node for node in self.graph.practices.named("ddd").reading.in_graph.nodes("Repository") if node.name == "OrderRepository")
            lines = NodeLines(repository, self.graph.file_texts)
            text = lines.text
            lines.write_over(text[:1] + text[2:])

        with it("should move the other practice's nodes below it up by the line taken out"):
            expect(_start_of(self.graph, "clean_engineering", "OrderLine")).to(equal(self.order_line_was - 1))

        with it("should leave the other practice's nodes above it where they were"):
            expect(_start_of(self.graph, "clean_engineering", "Order")).to(equal(self.order_was))

        with it("should end the other practice's node of the file on the file's last line"):
            held = self.graph.practices.named("clean_engineering").reading.in_graph.file_node(_ORDER_CODE)
            expect(held.source.end_line).to(equal(len((self.root / _ORDER_CODE).read_text(encoding="utf-8").splitlines())))

    with context("that the other practice names its root in another spelling"):
        with before.all:
            clean_engineering = self.graph.practices.named("clean_engineering").reading.in_graph
            clean_engineering.source_root_path = self.root / "ordering" / ".."
            self.order_line_was = _start_of(self.graph, "clean_engineering", "OrderLine")
            repository = next(node for node in self.graph.practices.named("ddd").reading.in_graph.nodes("Repository") if node.name == "OrderRepository")
            lines = NodeLines(repository, self.graph.file_texts)
            lines.write_over(lines.text[:1] + lines.text[2:])

        with it("should still move the other practice's nodes below the lines written"):
            expect(_start_of(self.graph, "clean_engineering", "OrderLine")).to(equal(self.order_line_was - 1))
