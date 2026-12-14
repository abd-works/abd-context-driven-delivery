"""A UX map of forty screens beside a story map of eight hundred stories, for timing how long a link between them takes
to be written: the map kept nested or as the knowledge graph's slice, with its board and its mockup's page beside it,
and each combination of kind of node, relation, operation, way in and number of nodes to time on it (*LinkCell*). Its
drawing is left out, as a drawing has no time limit."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from harness.graph.graph import Graph
from harness.metrics.measure_types import SPEED
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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
    return {"name": f"Screen {number}", "story_keys": [f"[Browse Book List](#{shop.BROWSE})"], "state": {"page": f"screen {number}"},
            "regions": regions, "interactions": [_pair()]}


def _sliced(nested: str, stories: dict[str, str]) -> str:
    """The nested map's text, kept as the knowledge graph's slice, its links followed into stories."""
    with SPEC_FOLDERS.temporary() as folder:
        root = Path(folder).resolve()
        for file, text in {**shop.FILES, **stories, MAP_FILE: nested}.items():
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(text, encoding="utf-8")
        graph = Graph()
        graph.load_working_copy(str(root), {"stories": str(root), "ux": str(root / "ux")}, force=True)
        return UxGraphSlice(graph).text_of("ux.json")


class LinkedMapProject(ShopProject):
    """The shop project holding the map of forty screens and the eight hundred stories, the map kept as the knowledge
    graph's slice when sliced."""

    def __init__(self, sliced: bool) -> None:
        stories = _story_files()
        shown = JsonUxMap().parse(json.dumps({"name": "Shop", "screens": [_screen(number) for number in range(SCREENS)]}))
        nested = shown.save()
        super().__init__(ux_map=_sliced(nested, stories) if sliced else nested, files=stories, beside={
            "ux/ux.whiteboard": WhiteboardUxMap().render(shown), "ux/shop.html": HtmlUxMap().copy_of(shown).save()})


@dataclass(frozen=True)
class LinkCell:
    """One combination to time: edits, each a node tool with its arguments, made by one call of their tool or of
    graph.batch on a map kept as keeping says, its figure kept under the cell's identity."""

    kind: str
    relation: str
    operation: str
    keeping: str
    edits: tuple[dict, ...]

    @property
    def way_in(self) -> str:
        return "node-tool" if len(self.edits) == 1 else "graph-batch"

    @property
    def identity(self) -> str:
        size = "one-node" if len(self.edits) == 1 else f"{len(self.edits)}-nodes"
        return "/".join((f"ux-{self.kind}", f"{self.operation}-{self.relation}", self.way_in, f"{self.keeping}-map", size))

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
    "showsScenarios": (f"{_STOCK}/shelf-7/stock-shelf-7-book-3/book-3-on-its-shelf", f"{_STOCK}/shelf-31/stock-shelf-31-book-12/book-12-in-the-store"),
    "showsSteps": (f"{shop.SCENARIO}/step-4", f"{shop.SCENARIO}/step-5"),
}
_OPERATIONS = ("link", "relink", "unlink")


def _edit(kind: str, relation: str, operation: str, path: str) -> dict:
    first, then = _TARGETS[relation]
    named = {"link": {"target": first}, "relink": {"old": first, "new": then}, "unlink": {"target": then}}[operation]
    return {"tool": f"{kind}.{operation}", "arguments": {"file": MAP_FILE, "read_path": path, "relation": relation, **named}}


def link_cells(keeping: str) -> Iterator[LinkCell]:
    """Each combination on a map kept as keeping says (nested or sliced), in an order where each has what it needs: a
    link is added, then pointed at another node, then taken out, on the same nodes."""
    relations = ("shows", "showsScenarios", *(("showsSteps",) if keeping == "sliced" else ()))
    paths = {"screen": "shop/screen-38", "control": "shop/screen-39/region-1/control-1-1"}
    for kind, path in paths.items():
        for relation in relations:
            for operation in _OPERATIONS:
                yield LinkCell(kind, relation, operation, keeping, (_edit(kind, relation, operation, path),))
    for size in (size for size in LIMITS if size > 1):
        changed = [f"shop/screen-{number % SCREENS}/region-2/control-2-{number // SCREENS}" for number in range(size)]
        for relation in relations:
            for operation in _OPERATIONS:
                yield LinkCell("control", relation, operation, keeping, tuple(_edit("control", relation, operation, path) for path in changed))
