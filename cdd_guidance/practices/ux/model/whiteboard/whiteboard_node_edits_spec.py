"""A node of a UX map edited in its JSON document, drawn on the board beside it: the board drawn again from the graph,
each element under the id the render now gives it, where the person placed it."""

import inspect
from pathlib import Path

from expects import be_none, be_true, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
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
            change = self.map.kept(screen, "rename", {"name": "Basket"})
            inspect.unwrap(Screen.rename)(screen, "Basket")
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
            region.part_put_in("Control", "Checkout Now", control_type="button")
            self.written = self.map.drawn(region, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should put the control's card on the board"):
            expect([text for text in self.map.texts("control") if text.startswith("**Checkout Now**")]).to(equal(["**Checkout Now**\n*button*"]))
