"""A node of a UX map edited in its JSON document, drawn on the board beside it: the board drawn again from the graph,
each element under the id the render now gives it, where the person placed it."""

import inspect
from pathlib import Path

from expects import be_none, be_true, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
from harness.graph.links_to_moved import LinksToMoved
from harness.graph.rule_fixture import RuleFixture
from harness.whiteboard import Whiteboard

_MAP_FILE = "ux/ux.json"
_BOARD_FILE = "ux/ux.whiteboard"
_MAP = JsonUxMap().parse((Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")).save()
_BOARD = WhiteboardUxMap().render(JsonUxMap().parse(_MAP))


class _DrawnMap:
    """The ordering map in a project of its own, with its board beside it, read into the graph by the UX practice."""

    def __init__(self) -> None:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: _MAP, _BOARD_FILE: _BOARD})
        self.nodes = self.fixture.practice.reading.in_graph

    def node(self, node_type: str, name: str):
        return next(node for node in self.nodes.nodes() if node.type == node_type and node.name == name and node.source.file == _MAP_FILE)

    def kept(self, node, operation: str, arguments: dict) -> NodeChange:
        """The change an edit of node about to be made makes, kept with what the board draws before it and appended to
        the graph's change log, as ``persist`` keeps it: a rename drawn onto no drawing pairs the board's elements with
        the render's by the paths the log brings them to (*DrawnBefore* ``drawn_now``), so a change the log never took
        leaves the old element beside the new."""
        return node.persisted_on.changes.append(node._with_places_kept(NodeChange("ux", node.path, _MAP_FILE, operation, arguments, node_name=node.name)))

    def drawn(self, node, change: NodeChange) -> bool:
        """Whether change, already made in the JSON document, was drawn on the board."""
        return node.lines_written_in("claude_artifact", change)

    @property
    def board(self) -> Whiteboard:
        return Whiteboard.from_text((self.fixture.root / _BOARD_FILE).read_text(encoding="utf-8"))

    def texts(self, role: str) -> list[str]:
        """The text of each element of role on the board."""
        return [element.text for element in self.board.elements if element.id.role == role]


class _SessionOutput:
    """What a session keeps for one fidelity: the formats switched on for it, and no file placed beside another."""

    def __init__(self, chosen: list[str]) -> None:
        self.chosen_formats = chosen
        self.written = self

    def saved_beside(self, source: Path, format: str) -> None:
        return None


def _switched_on(map: _DrawnMap, chosen: dict[str, list[str]]) -> None:
    """Switch on, for each fidelity of the map's practice named in chosen, the formats chosen names for it."""
    for fidelity in map.fixture.practice.fidelities:
        fidelity.work_in(_SessionOutput(chosen.get(fidelity.name, [])))


def _region_box(board: Whiteboard) -> tuple:
    region = next(element for element in board.elements if element.id.role == "region")
    return (region.box.x, region.box.y, region.box.w, region.box.h)


with description("a node of a UX map edited in its JSON document, drawn on the board beside it"):
    with context("a region renamed"):
        with before.all:
            self.map = _DrawnMap()
            region = self.map.node("Region", "product list")
            change = self.map.kept(region, "rename", {"name": "Products Shown"})
            inspect.unwrap(Screen.rename)(region, "Products Shown")
            self.written = self.map.drawn(region, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should name the region's section anew, with no section left under its old name"):
            expect(self.map.texts("region")).to(equal(["Products Shown"]))

    with context("a screen a transition joins renamed"):
        with before.all:
            self.map = _DrawnMap()
            screen = self.map.node("Screen", "Cart")
            # The transition's interaction is led to the screen's new path by its own relink, as the rename tool leads it.
            links = LinksToMoved(screen)
            held = links.held
            change = self.map.kept(screen, "rename", {"name": "Basket"})
            inspect.unwrap(Screen.rename)(screen, "Basket")
            links.led_on(held, change)
            self.written = self.map.drawn(screen, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should name the screen's section anew"):
            expect(self.map.texts("screen")).to(equal(["Catalog", "Basket", "Cart - Saved"]))

        with it("should draw the transition's arrow once, under the id its screens' new names give it"):
            expect(len([element for element in self.map.board.elements if element.id.role == "transition"])).to(equal(1))

    with context("a region's area edited, which its element's id carries"):
        with before.all:
            self.map = _DrawnMap()
            region = self.map.node("Region", "product list")
            change = self.map.kept(region, "edit_field", {"field": "area", "text": "main"})
            region.field_edited("area", "main")
            self.written = self.map.drawn(region, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should key the region's section by its new area, with no section left under the old one"):
            expect([element.id.parts[0] for element in self.map.board.elements if element.id.role == "region"]).to(equal(["main"]))

        with it("should keep the section where it was placed"):
            expect(_region_box(self.map.board)).to(equal(_region_box(Whiteboard.from_text(_BOARD))))

    with context("a control removed"):
        with before.all:
            self.map = _DrawnMap()
            control = self.map.node("Control", "Browse")
            change = control._with_places_kept(NodeChange("ux", control.path, _MAP_FILE, "remove", {}, node_name=control.name))
            control.removed()
            self.written = control.lines_written_in("claude_artifact", change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should take the control's card off the board"):
            expect(next((text for text in self.map.texts("control") if text.startswith("**Browse**")), None)).to(be_none)

    with context("a control added"):
        with before.all:
            self.map = _DrawnMap()
            region = self.map.node("Region", "product list")
            change = self.map.kept(region, "new_control", {"name": "Checkout Now", "control_type": "button"})
            region.added("Control", "Checkout Now", fields={"control_type": "button"})
            self.written = self.map.drawn(region, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should put the control's card on the board"):
            expect([text for text in self.map.texts("control") if text.startswith("**Checkout Now**")]).to(equal(["**Checkout Now**\n*button*"]))


# Card 0aa0e956f4df: the Claude artifact is the IA's whiteboard, drawn again after each edit, and the mockup's design
# canvas, which its render draws whole; switched on for the mockup alone, a node edit drew the IA's board beside the map.
with description("a node of a UX map edited in its JSON document, with the Claude artifact switched on by fidelity"):
    with context("on only for the mockup, which draws it as the design canvas"):
        with before.all:
            self.map = _DrawnMap()
            _switched_on(self.map, {"ia": ["json"], "mockup": ["claude_artifact"]})
            region = self.map.node("Region", "product list")
            change = self.map.kept(region, "rename", {"name": "Products Shown"})
            inspect.unwrap(Screen.rename)(region, "Products Shown")
            self.written = self.map.drawn(region, change)

        with after.all:
            _switched_on(self.map, {})

        with it("should pass, having no drawing to draw"):
            expect(self.written).to(be_true)

        with it("should leave the information architecture's board beside the map as it was"):
            expect(self.map.texts("region")).to(equal(["product list"]))

    with context("on for the information architecture and the mockup"):
        with before.all:
            self.map = _DrawnMap()
            _switched_on(self.map, {"ia": ["json", "claude_artifact"], "mockup": ["claude_artifact"]})
            region = self.map.node("Region", "product list")
            change = self.map.kept(region, "rename", {"name": "Products Shown"})
            inspect.unwrap(Screen.rename)(region, "Products Shown")
            self.written = self.map.drawn(region, change)

        with after.all:
            _switched_on(self.map, {})

        with it("should draw the rename on the information architecture's board"):
            expect(self.map.texts("region")).to(equal(["Products Shown"]))
