"""The Stories tree of the Knowledge Graph, as graph.explorer_trees and graph.explorer_branch answer it for a story map
with its thin slice: two areas under the practice's root, the Story Map holding its epics and the Increments holding
each increment, and each increment the stories it delivers, the same story nodes the map holds, joined by their
identity. The person, 2026-12-16: "increments (thin slices, whatever it is called) and story map are separate 2nd level
nodes with stories, and nodes need to show up in those two areas"; the tree listed every epic and every increment side
by side under the root."""

from pathlib import Path
from typing import Any

from expects import contain, equal, expect, not_
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph
from harness.installation.data_class import data_of

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SLICE, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORIES = {"practices": ["stories"]}
# A map whose epic and sub-epic carry the names of the two areas.
_NAMED_LIKE_AREAS = "# Story Map\n\n# (E) Story Map\n\n## (E) Increments\n\n### (S) Customer --> Add Book To Cart\n### (S) Customer --> Empty Cart\n"


def _labels(entry: dict[str, Any]) -> list[str]:
    return [child["label"] for child in entry["children"]]


def _child(entry: dict[str, Any], label: str) -> dict[str, Any]:
    return next(child for child in entry["children"] if child["label"] == label)


def _creations(entry: dict[str, Any]) -> list[tuple[str, str, dict[str, str]]]:
    """What entry offers to create, each the kind's label, the node tool that makes it and what that tool is sent
    besides the new node's name."""
    return [(each["label"], each["tool"], each["arguments"]) for each in entry["creations"]]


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

    with it("should offer at the root a new Epic and a new Increment, each made by the story map's own node tool"):
        expect(_creations(self.root)).to(equal([("Epic", "story-map.new_epic", {"file": MAP}), ("Increment", "story-map.new_increment", {"file": MAP})]))

    with it("should offer in the Story Map a new Epic, made by story-map.new_epic on the story map"):
        expect(_creations(self.story_map)).to(equal([("Epic", "story-map.new_epic", {"file": MAP})]))

    with it("should offer in the Increments a new Increment, made by story-map.new_increment on the story map"):
        expect(_creations(self.increments)).to(equal([("Increment", "story-map.new_increment", {"file": MAP})]))

    with it("should offer nothing to create on an epic's entry, whose own client adds its children"):
        expect(_child(self.story_map, "Sell Books")["creations"]).to(equal([]))

    with context("with only the thin slice's file listed"):
        with before.all:
            self.kept = self.shop.call("graph.explorer_trees", filter={**_STORIES, "paths": [SLICE]})[0]

        with it("should keep the Increments and leave out the Story Map, which holds nothing of that file"):
            expect(_labels(self.kept)).to(equal(["Increments"]))

    with context("with another practice's root"):
        with before.all:
            graph = Graph()
            graph.reads.open(Path(__file__).resolve().parent)
            part = graph.practices.named("clean_engineering").reading.in_graph
            graph.edges.link("owns", part.root, part.add_file("Module", "shop", "shop"))
            part.root.tree.rebuild()
            self.flat = data_of(graph.explorer_trees({"practices": ["clean_engineering"]}))[0]

        with it("should list its entries straight under it, in no area"):
            expect([(child["label"], child["node"]["type"]) for child in self.flat["children"]]).to(equal([("shop", "Module")]))

with description("a story opened under an increment, renamed by its path") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({file: FILES[file] for file in (MAP, SLICE)})
        self.shop.graph.reads.open_files([self.shop.root / MAP, self.shop.root / SLICE])
        root = self.shop.call("graph.explorer_trees", filter=_STORIES)[0]
        story = _child(_opened(self.shop, _child(_child(root, "Increments"), "Walking Skeleton")), "Add Book To Cart")
        self.shop.call("story.rename", file=MAP, read_path=story["node"]["path"], name="Put Book In Cart")
        root = self.shop.call("graph.explorer_trees", filter=_STORIES)[0]
        self.in_increment = _opened(self.shop, _child(_child(root, "Increments"), "Walking Skeleton"))
        self.in_sub_epic = _opened(self.shop, _child(_opened(self.shop, _child(_child(root, "Story Map"), "Sell Books")), "Fill Cart"))

    with after.all:
        self.made.remove()

    with it("should show the new name under its sub-epic in the Story Map"):
        expect(_labels(self.in_sub_epic)).to(equal(["Put Book In Cart", "Change Quantity", "Empty Cart"]))

    with it("should show the new name under its increment, the same node"):
        expect(_labels(self.in_increment)).to(equal(["Put Book In Cart", "Pay For Cart"]))

with description("a story map whose epic and sub-epic are named like the areas") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({MAP: _NAMED_LIKE_AREAS})
        self.shop.graph.reads.open_files([self.shop.root / MAP])
        self.root = self.shop.call("graph.explorer_trees", filter=_STORIES)[0]
        self.area = _child(self.root, "Story Map")
        self.epic = _child(self.area, "Story Map")

    with after.all:
        self.made.remove()

    with it("should hold the epic in the Story Map area"):
        expect(_labels(self.area)).to(equal(["Story Map"]))

    with it("should give the area an id and a path the epic does not have"):
        expect([self.area["node"]["node_id"], self.area["node"]["path"]]).to(not_(equal([self.epic["node"]["node_id"], self.epic["node"]["path"]])))

    with it("should give the area the empty path of the practice's root"):
        expect(self.area["node"]["path"]).to(equal(""))

    with it("should open the epic by its id to its sub-epic"):
        expect(_labels(_opened(self.shop, self.epic))).to(equal(["Increments"]))

    with it("should open the area by its id to the epic"):
        expect(_labels(_opened(self.shop, self.area))).to(equal(["Story Map"]))

    with it("should find an area at the area's id, not the practice's root"):
        held = self.shop.graph.node(self.area["node"]["node_id"])
        expect([held.is_area, held is self.shop.graph.practices.named("stories").reading.in_graph.root]).to(equal([True, False]))

    with it("should keep only the practice's root at the empty path, so nothing found by that path is an area"):
        at_empty = self.shop.graph.practices.named("stories").reading.in_graph.nodes_at_path("")
        expect([node.is_area for node in at_empty]).to(not_(contain(True)))


def _refusal(shop: Shop, tool: str, read_path: str, **arguments: Any) -> str:
    """What tool says when it refuses the edit, made on the node at read_path of the story map; empty when it was made."""
    try:
        shop.call(tool, file=MAP, read_path=read_path, **arguments)
    except Exception as refused:  # noqa: BLE001 - the example shows what a move onto an area answers
        return str(refused)
    return ""


with description("a move whose target is an area, at the place the panel names it by") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({file: FILES[file] for file in (MAP, SLICE)})
        self.shop.graph.reads.open_files([self.shop.root / MAP, self.shop.root / SLICE])
        self.map_before = self.shop.text(MAP)
        area = _child(self.shop.call("graph.explorer_trees", filter=_STORIES)[0], "Story Map")["node"]
        place = {"file": area["source"]["file"], "read_path": area["path"]}
        self.refused = [
            _refusal(self.shop, "epic.move_before", "sell-books", other=place),
            _refusal(self.shop, "epic.move_under", "sell-books/fill-cart", parent=place),
            _refusal(self.shop, "story.move_under", "sell-books/fill-cart/empty-cart", parent=place),
        ]

    with after.all:
        self.made.remove()

    with it("should refuse moving an epic before the Story Map, saying it is the top of the map and where to drop it"):
        expect(self.refused[0]).to(equal("move_before on Sell Books refused: Story Map is the top of the map, not an epic: drop it on an epic"))

    with it("should refuse moving a sub-epic under the Story Map, saying it is the top of the map and where to drop it"):
        expect(self.refused[1]).to(equal("move_under on Fill Cart refused: Story Map is the top of the map, not an epic: drop it on an epic"))

    with it("should refuse moving a story under the Story Map, saying it is the top of the map and where to drop it"):
        expect(self.refused[2]).to(equal("move_under on Empty Cart refused: Story Map is the top of the map, not an epic: drop it on an epic"))

    with it("should leave the story map as it was"):
        expect(self.shop.text(MAP)).to(equal(self.map_before))


with description("a new epic made by what the Story Map offers") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({file: FILES[file] for file in (MAP, SLICE)})
        self.shop.graph.reads.open_files([self.shop.root / MAP, self.shop.root / SLICE])
        offered = _child(self.shop.call("graph.explorer_trees", filter=_STORIES)[0], "Story Map")["creations"][0]
        self.shop.call(offered["tool"], **offered["arguments"], name="Gift Books")
        self.story_map = _child(self.shop.call("graph.explorer_trees", filter=_STORIES)[0], "Story Map")

    with after.all:
        self.made.remove()

    with it("should show the new epic last in the Story Map"):
        expect(_labels(self.story_map)).to(equal(["Sell Books", "Gift Books"]))
