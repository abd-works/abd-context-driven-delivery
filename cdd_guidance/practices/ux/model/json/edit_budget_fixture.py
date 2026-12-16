"""A UX map of forty screens beside a story map of eight hundred stories, for timing how long an edit of it takes to be
written: the map kept nested or as the knowledge graph's slice, with its mockup's page beside it, and each
combination of kind of node, edit, way in and number of nodes to time on it (*EditCell*): every link between the two
maps, and a rename, a field edit, a new control (last, and before another), a control moved to another region and a new
region, which show whether what holds for a link holds for the map's other edits. Its drawing and its board are left out, as a drawing has no time limit."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from dataclasses import dataclass

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from harness.metrics.measure_types import SPEED
from harness.metrics.target import Target

SCREENS, SUB_EPICS, STORIES_OF_EACH = 40, 40, 20
DATASET = "forty-screens-eight-hundred-stories"
_STOCK = "stock-books"
# The person's limit, in seconds, by the most nodes one action may change (2026-12-14); a larger one is split.
LIMITS = {1: 1.0, 5: 1.0, 20: 3.0, 50: 5.0}


def _story_files() -> dict[str, str]:
    """The shop's story map and scenarios, and beside them an epic of SUB_EPICS sub-epics of STORIES_OF_EACH stories,
    each story of two scenarios."""
    story_map = [shop.FILES[".context/story-map.md"], "# (E) Stock Books\n"]
    files = {}
    for area in range(SUB_EPICS):
        story_map.append(f"## (E) Shelf {area}\n" + "".join(f"### (S) Clerk --> Stock Shelf {area} Book {each}\n" for each in range(STORIES_OF_EACH)))
        written = "".join(
            f"## Story: Stock Shelf {area} Book {each}\n\n" + "".join(
                f"#### Scenario: {title}\n\n*Given* a Clerk\n*When* the Clerk stocks the book\n*Then* {title.lower()}\n\n"
                for title in (f"Book {each} on its shelf", f"Book {each} in the store"))
            for each in range(STORIES_OF_EACH))
        files[f"story_tests/{_STOCK}/shelf-{area}/shelf_{area}_story.test.md"] = f"# Sub-epic: Shelf {area}\n\n{written}"
    return {".context/story-map.md": "".join(story_map), **files}


def _pair() -> dict:
    return {"name": "the Customer picks Dune", "pair": {"when": shop.PICKS, "thens": [shop.SHOWN]}, "state": {"page": "book"}}


def _screen(number: int) -> dict:
    """Screen number of the map: three regions of three controls, the screen and each control carrying out one pair."""
    regions = [{"name": f"Region {area}", "area": "main", "controls": [
        {"name": f"Control {area}.{each}", "control_type": "button", "label": f"Do {each}", "interactions": [_pair()]} for each in range(3)]} for area in range(3)]
    return {"name": f"Screen {number}", "shows": [f"[Browse Book List](#{shop.BROWSE})"], "state": {"page": f"screen {number}"},
            "regions": regions, "interactions": [_pair()]}


class LinkedMapProject(ShopProject):
    """The shop project holding the map of forty screens and the eight hundred stories, the map kept as the knowledge
    graph's slice when sliced."""

    def __init__(self, sliced: bool) -> None:
        stories = _story_files()
        shown = JsonUxMap().parse(json.dumps({"name": "Shop", "screens": [_screen(number) for number in range(SCREENS)]}))
        nested = shown.save()
        super().__init__(ux_map=UxGraphSlice(shop.graph_read_from({**shop.FILES, **stories, MAP_FILE: nested})).text_of(shop.MAP_FILE) if sliced else nested, files=stories, beside={"ux/shop.html": HtmlUxMap().copy_of(shown).save()})


@dataclass(frozen=True)
class EditCell:
    """One combination to time: edits, each a node tool with its arguments, made by one call of their tool or of
    graph.batch on nodes of kind of a map kept as keeping says, its figure kept under the cell's identity. change names
    what the edits do, a link's with its relation, as ``link-shows``."""

    kind: str
    change: str
    keeping: str
    edits: tuple[dict, ...]

    @property
    def way_in(self) -> str:
        return "node-tool" if len(self.edits) == 1 else "graph-batch"

    @property
    def identity(self) -> str:
        size = "one-node" if len(self.edits) == 1 else f"{len(self.edits)}-nodes"
        return "/".join((f"ux-{self.kind}", self.change, self.way_in, f"{self.keeping}-map", size))

    @property
    def target(self) -> Target:
        return Target(self.identity, SPEED, LIMITS[len(self.edits)], DATASET, source=__name__)

    def timed(self, project: LinkedMapProject) -> tuple[float, list[str]]:
        """The seconds the call took, from the call until every format wrote it, and how each edit refused failed."""
        started = time.perf_counter()
        if len(self.edits) == 1:
            refused = [project.call_from_chat(self.edits[0]["tool"], self.edits[0]["arguments"])]
        else:
            refused = [edit["failure"] for edit in project.batch_from_chat(list(self.edits))["edits"]]
        return time.perf_counter() - started, [each for each in refused if each]


# What each relation is linked to and then pointed at: two stories, two scenarios, and the steps of a pair.
_TARGETS = {
    "shows": (f"{_STOCK}/shelf-7/stock-shelf-7-book-3", f"{_STOCK}/shelf-31/stock-shelf-31-book-12"),
    "shows_scenarios": (f"{_STOCK}/shelf-7/stock-shelf-7-book-3/book-3-on-its-shelf", f"{_STOCK}/shelf-31/stock-shelf-31-book-12/book-12-in-the-store"),
    "showsSteps": (f"{shop.SCENARIO}/step-4", f"{shop.SCENARIO}/step-5"),
}
_OPERATIONS = ("link", "relink", "unlink")


def _at(path: str) -> dict:
    return {"file": MAP_FILE, "read_path": path}


def _edit(kind: str, relation: str, operation: str, path: str) -> dict:
    first, then = _TARGETS[relation]
    named = {"link": {"target": first}, "relink": {"old": first, "new": then}, "unlink": {"target": then}}[operation]
    return {"tool": f"{kind}.{operation}", "arguments": {**_at(path), "relation": relation, **named}}


def edit_cells(keeping: str) -> Iterator[EditCell]:
    """Each combination on a map kept as keeping says (nested or sliced), in an order where each has what it needs: a
    link is added, then pointed at another node, then taken out, on the same nodes, and nodes are renamed last."""
    relations = ("shows", "shows_scenarios", *(("showsSteps",) if keeping == "sliced" else ()))
    paths = {"screen": "shop/screen-38", "control": "shop/screen-39/region-1/control-1-1"}
    for kind, path in paths.items():
        for relation in relations:
            for operation in _OPERATIONS:
                yield EditCell(kind, f"{operation}-{relation}", keeping, (_edit(kind, relation, operation, path),))
    for size in (size for size in LIMITS if size > 1):
        changed = [f"shop/screen-{number % SCREENS}/region-2/control-2-{number // SCREENS}" for number in range(size)]
        for relation in relations:
            for operation in _OPERATIONS:
                yield EditCell("control", f"{operation}-{relation}", keeping, tuple(_edit("control", relation, operation, path) for path in changed))
    for size in LIMITS:
        regions = [f"shop/screen-{number % SCREENS}/region-{number // SCREENS}" for number in range(size)]
        yield EditCell("control", "edit-label", keeping, tuple(
            {"tool": "control.edit_field", "arguments": {**_at(f"{region}/control-{region[-1]}-0"), "field": "label", "text": f"Labelled {size}"}} for region in regions))
        yield EditCell("region", "new-control", keeping, tuple(
            {"tool": "region.new_control", "arguments": {**_at(region), "name": f"Added {size}", "control_type": "button"}} for region in regions))
        put_first = [(region, f"Put First {size} {region[-1]}") for region in regions]
        yield EditCell("region", "new-control-before", keeping, tuple(
            {"tool": "region.new_control", "arguments": {**_at(region), "name": name, "control_type": "button", "before": f"{region}/control-{region[-1]}-0"}}
            for region, name in put_first))
        yield EditCell("control", "move-under", keeping, tuple(
            {"tool": "control.move_under", "arguments": {**_at(f"{region}/{name.lower().replace(' ', '-')}"), "parent": f"{region[:-1]}2"}}
            for region, name in put_first))
        yield EditCell("screen", "new-region", keeping, tuple(
            {"tool": "screen.new_region", "arguments": {**_at(region.rpartition("/")[0]), "name": f"Aside {size} {region[-1]}", "area": "side"}} for region in regions))
        yield EditCell("control", "rename", keeping, tuple(
            {"tool": "control.rename", "arguments": {**_at(f"{region}/added-{size}"), "name": f"Renamed {size}"}} for region in regions))
