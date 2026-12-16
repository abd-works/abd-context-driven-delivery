"""The Stories tree of the Knowledge Graph, as graph.explorer_trees and graph.explorer_branch answer it for a story map
with its thin slice: two areas under the practice's root, the Story Map holding its epics and the Increments holding
each increment, and each increment the stories it delivers, the same story nodes the map holds, joined by their
identity. The person, 2026-12-16: "increments (thin slices, whatever it is called) and story map are separate 2nd level
nodes with stories, and nodes need to show up in those two areas"; the tree listed every epic and every increment side
by side under the root."""

from typing import Any

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SLICE, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORIES = {"practices": ["stories"]}


def _labels(entry: dict[str, Any]) -> list[str]:
    return [child["label"] for child in entry["children"]]


def _child(entry: dict[str, Any], label: str) -> dict[str, Any]:
    return next(child for child in entry["children"] if child["label"] == label)


def _opened(shop: Shop, entry: dict[str, Any]) -> dict[str, Any]:
    """entry's branch, as the page opens it."""
    return shop.call("graph.explorer_branch", node_id=entry["node"]["node_id"], filter=_STORIES)


with description("the Stories tree of a story map with its thin slice") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({file: FILES[file] for file in (MAP, SLICE)})
        self.shop.graph.reads.open_files([self.shop.root / MAP, self.shop.root / SLICE])
        self.root = self.shop.call("graph.explorer_trees", filter=_STORIES)[0]
        self.story_map = _child(self.root, "Story Map")
        self.increments = _child(self.root, "Increments")
        self.skeleton = _opened(self.shop, _child(self.increments, "Walking Skeleton"))
        self.sell_books = _opened(self.shop, _child(self.story_map, "Sell Books"))
        self.fill_cart = _opened(self.shop, _child(self.sell_books, "Fill Cart"))

    with after.all:
        self.made.remove()

    with it("should hold the Story Map and the Increments as the two areas under the root"):
        expect(_labels(self.root)).to(equal(["Story Map", "Increments"]))

    with it("should hold the story map's epics in the Story Map"):
        expect(_labels(self.story_map)).to(equal(["Sell Books"]))

    with it("should open an epic of the Story Map to its sub-epics, as the story map nests them"):
        expect(_labels(self.sell_books)).to(equal(["Fill Cart", "Check Out", "Return Books"]))

    with it("should open a sub-epic to its stories"):
        expect(_labels(self.fill_cart)).to(equal(["Add Book To Cart", "Change Quantity", "Empty Cart"]))

    with it("should hold each increment of the thin slice in the Increments, in its order"):
        expect(_labels(self.increments)).to(equal(["Walking Skeleton", "Quantities"]))

    with it("should open an increment to the stories it delivers, each the story node the map holds"):
        delivered = {child["label"]: child["node"]["path"] for child in self.skeleton["children"]}
        expect(delivered).to(equal({"Add Book To Cart": "sell-books/fill-cart/add-book-to-cart", "Pay For Cart": "sell-books/check-out/pay-for-cart"}))

    with it("should open an area by its id to the entries the root holds there"):
        opened = self.shop.call("graph.explorer_branch", node_id=self.increments["node"]["node_id"], filter=_STORIES)
        expect([opened["label"], _labels(opened)]).to(equal(["Increments", ["Walking Skeleton", "Quantities"]]))

    with it("should keep an epic's path and id the same under the Story Map"):
        epic = _child(self.story_map, "Sell Books")["node"]
        held = self.shop.graph.node(epic["node_id"])
        expect([epic["path"], held.path, held.parent.type]).to(equal(["sell-books", "sell-books", "Practice"]))
