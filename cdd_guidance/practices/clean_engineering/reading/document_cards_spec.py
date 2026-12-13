"""The class cards of a model document a refresh tells changed (*DocumentCards*, card 3f1a7a65122c): a refresh of a
reworded document reads again the code of only the classes whose card changed, and the graph it leaves is the one a
fresh build of the files leaves."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.document_files import SECTIONS
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

_MODEL = """# Shop model

## shop

### Cart <<Entity>>

Holds what a shopper picked.

------
----
+ total(): number
+ empty(): boolean

### Till <<Entity>>

Rings up a cart.

------
----
+ ring(): number
"""
_CART = "export class Cart {\n  total() { return 1; }\n}\n"
_TILL = "export class Till {\n  ring() { return 2; }\n}\n"


with description("a model document describing two classes of the code, each in its own file"):
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-cards-"))
        (self.root / "src" / ".context").mkdir(parents=True)
        self.document = self.root / "src" / ".context" / "shop-model.md"
        self.document.write_text(_MODEL, encoding="utf-8")
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        (self.root / "src" / "till.ts").write_text(_TILL, encoding="utf-8")

        def loaded() -> Graph:
            graph = Graph()
            graph.kept_in = Path(tempfile.mkdtemp(prefix="cdd-cards-kept-", dir=self.root))
            graph.load_files(str(self.root), ["clean_engineering"], ["src"])
            return graph

        self.loaded = loaded
        self.graph = loaded()
        self.reading = self.graph.practices.opened["clean_engineering"].reading

        def rewritten(text: str) -> list[str]:
            self.document.write_text(text, encoding="utf-8")
            return [path.name for path in self.reading.read_with([self.document])]

        def state_of(graph: Graph) -> dict:
            # A File node's heading sections are kept the first time a view or a move of its lines asks for them
            # (*DocumentFiles*), so whether a graph holds them says what was asked of it, not what it read.
            for node in graph.practices.opened["clean_engineering"].reading.in_graph.nodes("File"):
                node.data.pop(SECTIONS, None)
            return graph_state(graph)

        def refreshed_as_built() -> dict:
            self.graph.refresh([str(self.document)])
            return state_differences(state_of(self.graph), state_of(loaded()))

        self.rewritten, self.refreshed_as_built = rewritten, refreshed_as_built

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with one class's description reworded"):
        with before.each:
            self.read = self.rewritten(_MODEL.replace("Rings up a cart.", "Rings up a whole cart."))

        with it("should read again the code of that class alone"):
            expect(self.read).to(equal(["till.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.refreshed_as_built()).to(equal({}))

    with context("with lines added above every card"):
        with before.each:
            self.read = self.rewritten(_MODEL.replace("## shop\n", "## shop\n\nThe shop's classes.\n", 1).replace("### Cart", "A line above the cart.\n\n### Cart", 1))

        with it("should read again the code of every class"):
            expect(self.read).to(equal(["cart.ts", "till.ts"]))

    with context("with a line added to the first card, moving the card below it"):
        with before.each:
            self.read = self.rewritten(_MODEL.replace("Holds what a shopper picked.", "Holds what a shopper picked.\nKept until checkout."))

        with it("should read again the code of the first class alone"):
            expect(self.read).to(equal(["cart.ts"]))

        with it("should leave the graph a fresh build leaves, the second class at its card's new lines"):
            expect(self.refreshed_as_built()).to(equal({}))

    with context("with a member the code does not declare taken off a card"):
        with before.each:
            self.read = self.rewritten(_MODEL.replace("+ empty(): boolean\n", ""))

        with it("should read again the code of that class"):
            expect(self.read).to(equal(["cart.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.refreshed_as_built()).to(equal({}))

    with context("with a card taken out"):
        with before.each:
            self.read = self.rewritten(_MODEL[: _MODEL.index("### Till")].rstrip() + "\n")

        with it("should read again the code of the class it described"):
            expect(self.read).to(equal(["till.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.refreshed_as_built()).to(equal({}))

    with context("with the document taken away"):
        with it("should read again the code of every class it described"):
            self.document.unlink()
            expect([path.name for path in self.reading.read_with([self.document])]).to(equal(["cart.ts", "till.ts"]))
