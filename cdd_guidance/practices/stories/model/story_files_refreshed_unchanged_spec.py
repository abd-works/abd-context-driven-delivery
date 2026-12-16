"""A story file the graph already holds as it reads, refreshed again, leaves the explorer tree as it was: each entry
counts the entries below it. The tree places again only the nodes an edge of changed, so an epic a refresh kept and put
under another object than its practice's root counted nothing below it, and looked empty in every tree of the graph page."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SCENARIOS, SLICE, Shop
from harness.agent_tools.agent_tools import ToolCall

# The thin slice is left out: its increments are read again with the map, and the whole tree is placed again for them.
_FILES = {file: text for file, text in FILES.items() if file != SLICE}


def _counts(shop: Shop) -> list[tuple[str, int]]:
    """Each entry below the Stories root in the explorer tree, with how many entries it says are below it."""
    return _counted(shop.call("graph.explorer_trees", filter={"practices": ["stories"]}))


def _counted(trees: list[dict]) -> list[tuple[str, int]]:
    """Each entry below the root, those the root shows in an area (the Story Map) counted from inside it."""
    below = (inside for tree in trees for entry in tree["children"] for inside in (entry["children"] if entry["node"]["type"] == "Area" else [entry]))
    return [(entry["label"], entry["children_left_out"]) for entry in below]


with description("a story file the graph holds as it reads, refreshed again"):
    with before.all:
        self.shop = Shop(_FILES)
        self.before = _counts(self.shop)

    with it("should start from an epic with its sub-epics counted below it"):
        expect(self.before).to(equal([("Sell Books", 3)]))

    with context("the story map"):
        with before.all:
            self.shop.call("graph.refresh", paths=[MAP])
            self.once = _counts(self.shop)
            self.shop.call("graph.refresh", paths=[MAP])

        with it("should leave each epic counting what is below it"):
            expect(self.once).to(equal(self.before))

        with it("should leave it so at the next refresh too"):
            expect(_counts(self.shop)).to(equal(self.before))

    with context("a scenarios file"):
        with before.all:
            self.shop.call("graph.refresh", paths=[SCENARIOS])
            self.shop.call("graph.refresh", paths=[SCENARIOS])

        with it("should leave each epic counting what is below it"):
            expect(_counts(self.shop)).to(equal(self.before))

    with context("the story map, saved by the person, read by the graph page's trees and then opened in the Files app"):
        with before.all:
            self.saved = Shop(_FILES)
            _counts(self.saved)
            path = self.saved.root / MAP
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            session = ToolCall({}, self.saved.root).session
            session.graph_trees([MAP])
            session.file(MAP, folds=True).reaches

        with it("should leave each epic counting what is below it"):
            expect(_counts(self.saved)).to(equal(self.before))
