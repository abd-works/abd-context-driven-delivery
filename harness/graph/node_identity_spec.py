"""A node's identity: none, since the graph names a node by its path, and a mark or comment an older file still
carries gives it none."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_CART = "export class Cart {\n  total() { return 1; }\n}\n"
_LEDGER = "export class Ledger {  // id:cl-7m3q1z\n  total() { return 1; }\n}\n"


_STORY_MAP = (
    "# Story Map — Board\n\n"
    "# (E) Move Work On Board <!-- id:ep-7m3q1z -->\n\n"
    "## (E) Display Board\n\n"
    "### (S) Person --> Open Board <!-- id:st-4k2p9x -->\n\n"
    "### (S) Board Pane --> Draw Columns\n"
)


def _story(graph: Graph, name: str):
    in_graph = graph.practices.named("stories").reading.in_graph
    return next(node for node in in_graph.nodes() if node.name == name and node.type == "Story")


def _cart(graph: Graph):
    in_graph = graph.practices.named("clean_engineering").reading.in_graph
    return next(node for node in in_graph.nodes() if node.name == "Cart" and node.type != "File")


with description("a node's identity"):
    with before.all:
        self.root = Path(tempfile.mkdtemp())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        self.in_graph = self.graph.practices.named("clean_engineering").reading.in_graph

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that no format carried"):
        with it("should be empty"):
            expect(_cart(self.graph).identity).to(equal(""))

    with context("that a markdown line written before nodes were named by their paths still carries"):
        with before.all:
            (self.root / "board" / ".context").mkdir(parents=True)
            (self.root / "board" / ".context" / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
            self.stories = Graph()
            self.stories.load_files(str(self.root), ["stories"], ["board/.context/story-map.md"])

        with it("should give the node the line writes no identity, since the graph names it by its path"):
            expect(_story(self.stories, "Open Board").identity).to(equal(""))

        with it("should leave the node's name without the mark"):
            expect(_story(self.stories, "Open Board").name).to(equal("Open Board"))

        with it("should leave a node whose line carries none without an identity"):
            expect(_story(self.stories, "Draw Columns").identity).to(equal(""))

    with context("that a code class's declaration written before nodes were named by their paths still carries"):
        with before.all:
            (self.root / "src" / "ledger.ts").write_text(_LEDGER, encoding="utf-8")
            self.ledger = Graph()
            self.ledger.load_files(str(self.root), ["clean_engineering"], ["src/ledger.ts"])

        with it("should give the class the code declares no identity, since the graph names it by its path"):
            in_graph = self.ledger.practices.named("clean_engineering").reading.in_graph
            ledger = next(node for node in in_graph.nodes() if node.name == "Ledger" and node.type != "File")
            expect(ledger.identity).to(equal(""))
