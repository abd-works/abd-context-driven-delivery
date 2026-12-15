"""The class cards of a model document a refresh tells changed (*DocumentCards*, card 3f1a7a65122c): a refresh of a
reworded document reads again the code of only the classes whose card changed, and the graph it leaves is the one a
fresh build of the files leaves."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences
from harness.graph.waiting_shop_spec_support import CARD, FILES, Shop
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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


class _Shop:
    """A shop's code and its model document in a folder of their own, read into a graph."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="cards-"))
        (self.root / "src" / ".context").mkdir(parents=True)
        self.document = self.root / "src" / ".context" / "shop-model.md"
        self.document.write_text(_MODEL, encoding="utf-8")
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        (self.root / "src" / "till.ts").write_text(_TILL, encoding="utf-8")
        self.graph = self.loaded()
        self.reading = self.graph.practices.opened["clean_engineering"].reading

    def loaded(self) -> Graph:
        """A graph built afresh from the shop's files."""
        graph = Graph()
        graph.kept_in = Path(SPEC_FOLDERS.made(prefix="cards-kept-", dir=self.root))
        graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        return graph

    def rewritten(self, text: str) -> list[str]:
        """The names of the code files the reading reads again once the document holds text."""
        self.document.write_text(text, encoding="utf-8")
        return [path.name for path in self.reading.read_with([self.document])]

    def refreshed_as_built(self) -> dict:
        """How the graph, refreshed with the document, differs from a fresh build of the files."""
        self.graph.refresh([str(self.document)])
        return state_differences(graph_state(self.graph), graph_state(self.loaded()))

    def leave(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


# Each context reads its shop once for its examples, which read what it found and refresh the graph after it, in turn:
# a shop read afresh for each example took most of a unit example's budget before the example began.
with description("a model document describing two classes of the code, each in its own file"):
    with context("with one class's description reworded"):
        with before.all:
            self.shop = _Shop()
            self.read = self.shop.rewritten(_MODEL.replace("Rings up a cart.", "Rings up a whole cart."))

        with after.all:
            self.shop.leave()

        with it("should read again the code of that class alone"):
            expect(self.read).to(equal(["till.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.shop.refreshed_as_built()).to(equal({}))

    with context("with lines added above every card"):
        with before.all:
            self.shop = _Shop()
            self.read = self.shop.rewritten(_MODEL.replace("## shop\n", "## shop\n\nThe shop's classes.\n", 1).replace("### Cart", "A line above the cart.\n\n### Cart", 1))

        with after.all:
            self.shop.leave()

        with it("should read again the code of every class"):
            expect(self.read).to(equal(["cart.ts", "till.ts"]))

    with context("with a line added to the first card, moving the card below it"):
        with before.all:
            self.shop = _Shop()
            self.read = self.shop.rewritten(_MODEL.replace("Holds what a shopper picked.", "Holds what a shopper picked.\nKept until checkout."))

        with after.all:
            self.shop.leave()

        with it("should read again the code of the first class alone"):
            expect(self.read).to(equal(["cart.ts"]))

        with it("should leave the graph a fresh build leaves, the second class at its card's new lines"):
            expect(self.shop.refreshed_as_built()).to(equal({}))

    with context("with a member the code does not declare taken off a card"):
        with before.all:
            self.shop = _Shop()
            self.read = self.shop.rewritten(_MODEL.replace("+ empty(): boolean\n", ""))

        with after.all:
            self.shop.leave()

        with it("should read again the code of that class"):
            expect(self.read).to(equal(["cart.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.shop.refreshed_as_built()).to(equal({}))

    with context("with a card taken out"):
        with before.all:
            self.shop = _Shop()
            self.read = self.shop.rewritten(_MODEL[: _MODEL.index("### Till")].rstrip() + "\n")

        with after.all:
            self.shop.leave()

        with it("should read again the code of the class it described"):
            expect(self.read).to(equal(["till.ts"]))

        with it("should leave the graph a fresh build leaves"):
            expect(self.shop.refreshed_as_built()).to(equal({}))

    with context("with the document taken away"):
        with before.all:
            self.shop = _Shop()
            self.shop.document.unlink()

        with after.all:
            self.shop.leave()

        with it("should read again the code of every class it described"):
            expect([path.name for path in self.shop.reading.read_with([self.shop.document])]).to(equal(["cart.ts", "till.ts"]))

    with context("changed above the code of a class that is read again alone, as a push that changes both leaves them"):
        with before.all:
            self.shop = Shop()
            self.document = self.shop.project.root / CARD
            self.document.write_text(FILES[CARD].replace("# work\n", "# work\n\nWhat the shop does.\n"), encoding="utf-8", newline="\n")
            self.read = self.shop.project.graph.practices.opened["clean_engineering"].reading.read_with([(self.shop.project.root / "work/job.py").resolve()])
            self.shop.read_changed("work/job.py")

        with after.all:
            projects_closed()

        with it("should be read again with that code, since the class takes its place on its card as the document is now"):
            expect([path.name for path in self.read]).to(contain("work-model.md"))

        with it("should take a class added after the card, the graph's lines of it and the text edited being of one read"):
            self.shop.called("ooad-class.new_class_after", file=CARD, read_path="work/job", name="Extra")
            expect(self.document.read_text(encoding="utf-8")).to(contain("What the shop does.\n\n## Job\n\n------\n----\n+ run(): None\n\n## Extra\n"))

        with it("should not be read again with code once the graph holds it as it is"):
            expect(self.shop.project.graph.practices.opened["clean_engineering"].reading.read_with([(self.shop.project.root / "work/job.py").resolve()])).to(equal([]))
