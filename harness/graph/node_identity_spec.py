"""A node's identity: the id every format it is written in carries, minted once and never made from its name, so the
graph knows a node read from one format is the same node read from another, through a rename."""

import shutil
import tempfile
from pathlib import Path

from expects import be_none, equal, expect, have_length, match
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph, minted_identity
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

    with context("that is minted"):
        with it("should start with the first two letters of the node's type"):
            expect(minted_identity("Story")).to(match(r"^st-[0-9a-z]{6}$"))

        with it("should differ from every other one minted"):
            expect({minted_identity("Story") for _ in range(200)}).to(have_length(200))

    with context("that a format carried"):
        with before.all:
            _cart(self.graph).carry_identity("cl-4k2p9x")

        with it("should be the node's identity"):
            expect(_cart(self.graph).identity).to(equal("cl-4k2p9x"))

        with it("should find the node in its practice"):
            expect(self.in_graph.node_with_identity("cl-4k2p9x")).to(equal(_cart(self.graph)))

        with it("should find no node for an identity no node carries"):
            expect(self.in_graph.node_with_identity("cl-000000")).to(be_none)

        with context("and the graph is saved and read back"):
            with before.all:
                self.restored = Graph()
                self.restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.graph).text))

            with it("should keep the identity"):
                expect(_cart(self.restored).identity).to(equal("cl-4k2p9x"))

            with it("should find the node by it"):
                restored = self.restored.practices.named("clean_engineering").reading.in_graph
                expect(restored.node_with_identity("cl-4k2p9x")).to(equal(_cart(self.restored)))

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
            expect(in_graph.node_with_identity("cl-7m3q1z")).to(be_none)
