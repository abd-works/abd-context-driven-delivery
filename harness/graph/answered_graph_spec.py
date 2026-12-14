"""What the graph's kept worker answered last, and what changed since, found among what a refresh touched
(*AnsweredGraph*, card 2f5349326f11). Each answer is compared with that of the two whole graphs, the one before the
change and the one after it, written out and compared node by node and edge by edge."""

import shutil
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.answered_graph import AnsweredGraph
from harness.graph.graph import Graph
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import GraphChanges, SavedGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FILES = {
    "src/cart.ts": "export class Cart {\n  total() { return this.tax(); }\n  tax() { return 1; }\n}\n",
    "src/shelf.ts": "import { Cart } from './cart';\nexport class Shelf {\n  stock(cart: Cart) { return cart.total(); }\n}\n",
    "src/till.ts": "import { Cart } from './cart';\nexport class Till {\n  ring(cart: Cart) { try { return cart.total(); } catch (e) { } }\n}\n",
}
_GROWN = "export class Cart {\n  count() { return 2; }\n  total() { return this.count(); }\n  tax() { return 1; }\n}\n"
_MOVED = "// the shop's cart\n\n" + _FILES["src/cart.ts"]
_SWAPPED = "export class Cart {\n  tax() { return 1; }\n  total() { return this.tax(); }\n}\n"
_RENAMED = _FILES["src/cart.ts"].replace("Cart", "Basket")


class _Shop:
    """A shop's graph, answered once, then read again as its files change."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="answered-"))
        for file, text in _FILES.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.graph.kept_in = self.root / "kept"
        self.graph.load_files(str(self.root), ["clean_engineering", "ddd"], ["src"])
        self.whole = SavedGraph.from_graph(self.graph)
        self.answered = AnsweredGraph(self.graph)

    def refreshed(self, file: str, text: str | None) -> tuple[GraphChanges, GraphChanges]:
        """What changed once file holds text, or is gone, as answered, and as the two whole graphs tell it."""
        if text is None:
            (self.root / file).unlink()
        else:
            (self.root / file).write_text(text, encoding="utf-8")
        self.graph.refresh([str(self.root / file)])
        return self.told()

    def told(self) -> tuple[GraphChanges, GraphChanges]:
        """What changed since the last answer, as answered, and as the two whole graphs tell it."""
        earlier, self.whole = self.whole, SavedGraph.from_graph(self.graph)
        return self.answered.changes(), GraphChanges.between(earlier, self.whole)

    def leave(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _told(changes: GraphChanges) -> dict:
    """The changes, what is dropped in no order, since a graph takes it out in any."""
    return {
        key: {**practice.record, "dropped_nodes": sorted(practice.dropped_nodes), "dropped_edges": sorted(practice.dropped_edges)}
        for key, practice in changes.practices.items()
    }


with description("what changed in a graph since it was answered last"):
    with before.all:
        # The first graph a process reads loads the code's parsers and the practices' guidance, 70 ms once.
        _Shop().leave()

    with before.each:
        self.shop = _Shop()

    with after.each:
        self.shop.leave()

    with it("should be nothing while nothing did"):
        answered, _whole = self.shop.told()
        expect([key for key, changes in answered.practices.items() if not changes.is_empty]).to(be_empty)

    with context("as the two whole graphs tell it"):
        with it("should be the same after a member is added"):
            answered, whole = self.shop.refreshed("src/cart.ts", _GROWN)
            expect(_told(answered)).to(equal(_told(whole)))

        with it("should be the same after a comment moves every line of a file"):
            answered, whole = self.shop.refreshed("src/cart.ts", _MOVED)
            expect(_told(answered)).to(equal(_told(whole)))

        with it("should be the same after two members change places"):
            answered, whole = self.shop.refreshed("src/cart.ts", _SWAPPED)
            expect(_told(answered)).to(equal(_told(whole)))

        with it("should be the same after a class others name is renamed"):
            answered, whole = self.shop.refreshed("src/cart.ts", _RENAMED)
            expect(_told(answered)).to(equal(_told(whole)))

        with it("should be the same after a file is deleted"):
            answered, whole = self.shop.refreshed("src/cart.ts", None)
            expect(_told(answered)).to(equal(_told(whole)))

        with it("should be the same after a violation is gone"):
            answered, whole = self.shop.refreshed("src/till.ts", _FILES["src/till.ts"].replace("try { return cart.total(); } catch (e) { }", "return cart.total();"))
            expect(_told(answered)).to(equal(_told(whole)))

        # Four refreshes of one graph take longer than a unit example: they are made once for the examples below.
        with context("for several changes, one after another"):
            with before.all:
                shop = _Shop()
                self.told = [shop.refreshed("src/cart.ts", text) for text in (_GROWN, _SWAPPED, None, _FILES["src/cart.ts"])]
                shop.leave()

            with it("should be the same after the first, a member added"):
                expect(_told(self.told[0][0])).to(equal(_told(self.told[0][1])))

            with it("should be the same after the second, two members changing places"):
                expect(_told(self.told[1][0])).to(equal(_told(self.told[1][1])))

            with it("should be the same after the third, the file deleted"):
                expect(_told(self.told[2][0])).to(equal(_told(self.told[2][1])))

            with it("should be the same after the fourth, the file written again"):
                expect(_told(self.told[3][0])).to(equal(_told(self.told[3][1])))

        with it("should be the same after more nodes were touched than are kept for a reader"):
            self.shop.graph.practices.opened["clean_engineering"].reading.in_graph.touched.forget()
            answered, whole = self.shop.refreshed("src/cart.ts", _GROWN)
            expect(_told(answered)).to(equal(_told(whole)))

    with it("should name no node of a file the refresh left as it was"):
        answered, _whole = self.shop.refreshed("src/cart.ts", _GROWN)
        expect([node.name for node in answered.practices["clean_engineering"].nodes]).not_to(contain("stock"))

    # Card e4ac104994da: after a restart the rules not yet run name every node, and each answer of a check after an edit
    # carried the whole list back to the server, about 9 MB, though the check ran the rules of a few dozen nodes.
    with context("with the rules of every node not yet run"):
        with before.each:
            root = self.shop.graph.practices.opened["clean_engineering"].reading.in_graph.root
            self.not_run = sorted(node.node_id for node in self.shop.graph.practices.opened["clean_engineering"].reading.in_graph.nodes())
            RulesNotRun(root).add(set(), set(self.not_run))
            self.shop.answered = AnsweredGraph(self.shop.graph)
            RulesNotRun(root).run_for({self.not_run[0]})
            self.answer = self.shop.answered.changes().practices["clean_engineering"]

        with it("should answer of the rules not yet run only the node whose rules ran"):
            expect(sorted(self.answer.root_facts.rules_not_run.ran_nodes)).to(equal([self.not_run[0]]))

        with it("should answer none of the root's facts whole"):
            expect(self.answer.root_facts.changed).to(equal({}))
