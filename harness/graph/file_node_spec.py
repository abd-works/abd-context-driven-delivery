"""A markdown file a practice reads, held on the graph as a File node: one node for the whole file, named by the file,
which holds each node read from it, so a view asks the graph which nodes a file holds instead of reading the file
again. A code file a practice reads gets none, since its classes and modules already stand for it."""

import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "board/.context/story-map.md"
_STORY_MAP = (
    "# Story Map — Board\n\n"
    "# (E) Move Work On Board\n\n"
    "## (E) Display Board\n\n"
    "### (S) Person --> Open Board\n\n"
    "### (S) Board Pane --> Draw Columns\n"
)
_CART = "export class Cart {\n  total() { return 1; }\n}\n"


with description("a markdown file a practice reads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.stories = self.graph.practices.named("stories").reading.in_graph
        self.file = self.stories.file_node(_MAP_FILE)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is read into the graph"):
        with it("should be held as a File node named by the file"):
            expect((self.file.type, self.file.name)).to(equal(("File", "story-map.md")))

        with it("should place the File node at the whole file"):
            expect((self.file.source.file, self.file.source.start_line, self.file.source.end_line)).to(equal((_MAP_FILE, 1, _STORY_MAP.count("\n"))))

        with it("should hold each node read from the file"):
            held = {edge.child.name for edge in self.graph.edges.from_parent("holds", self.file)}
            expect(held).to(contain("Open Board", "Draw Columns", "Display Board"))

    with context("beside a code file a practice reads"):
        with before.all:
            self.code = Graph()
            self.code.load_files(str(self.root), ["clean_engineering"], ["src"])

        with it("should hold no File node for the code file"):
            expect(self.code.practices.named("clean_engineering").reading.in_graph.file_node("src/cart.ts")).to(be_none)
