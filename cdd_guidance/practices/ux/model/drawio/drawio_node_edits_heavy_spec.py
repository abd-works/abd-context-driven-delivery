"""A node of a UX map edited in its JSON document, drawn in the draw.io information architecture beside it: the drawing
drawn again from the graph through the drawio_ux CLI, each cell under the id the render now gives it. Heavy, since each
render runs the CLI in Node."""

import inspect
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.drawio.nodes import DrawioUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
from harness.graph.rule_fixture import RuleFixture

_MAP_FILE = "ux/ux.json"
_DRAWING_FILE = "ux/ux.drawio"
_MAP = JsonUxMap().parse((Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")).save()


class _DrawnMap:
    """The ordering map in a project of its own, with its drawing beside it, read into the graph by the UX practice."""

    def __init__(self) -> None:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: _MAP, _DRAWING_FILE: DrawioUxMap().render(JsonUxMap().parse(_MAP))})
        self.nodes = self.fixture.practice.reading.in_graph

    def node(self, node_type: str, name: str):
        return next(node for node in self.nodes.nodes() if node.type == node_type and node.name == name and node.source.file == _MAP_FILE)

    def drawn(self, node, change: NodeChange) -> bool:
        """Whether the edit, already made in the JSON document, was drawn in the drawing."""
        return node.lines_written_in("drawio", change)

    @property
    def read_back(self) -> DrawioUxMap:
        return DrawioUxMap().parse((self.fixture.root / _DRAWING_FILE).read_text(encoding="utf-8"))

    def controls(self) -> list[tuple[str, str]]:
        """Each control the drawing draws on the Catalog screen, with its type."""
        catalog = next(screen for screen in self.read_back.screens if screen.name == "Catalog")
        return [(control.name, control.control_type) for region in catalog.regions for control in region.controls]


def _change(node, operation: str, arguments: dict, name_before: str = "") -> NodeChange:
    return NodeChange("ux", node.path, _MAP_FILE, operation, arguments, node_name=name_before or node.name)


def _kept(node, change: NodeChange) -> NodeChange:
    """change, kept with what the drawing draws before it and appended to the graph's change log, as ``persist`` keeps
    it: a rename drawn onto no drawing pairs the drawing's cells with the render's by the paths the log brings them to
    (*DrawnBefore* ``drawn_now``), so a change the log never took leaves the old cell beside the new."""
    return node.persisted_on.changes.append(node._with_places_kept(change))


with description("a node of a UX map edited in its JSON document, drawn in the drawing beside it"):
    with context("a region renamed"):
        with before.all:
            self.map = _DrawnMap()
            region = self.map.node("Region", "product list")
            change = _kept(region, _change(region, "rename", {"name": "Products Shown"}))
            inspect.unwrap(Screen.rename)(region, "Products Shown")
            self.written = self.map.drawn(region, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should draw the region under its new name"):
            catalog = next(screen for screen in self.map.read_back.screens if screen.name == "Catalog")
            expect([region.name for region in catalog.regions]).to(equal(["Products Shown"]))

    with context("a control's type edited"):
        with before.all:
            self.map = _DrawnMap()
            control = self.map.node("Control", "Browse")
            change = _kept(control, _change(control, "edit_field", {"field": "control_type", "text": "link"}))
            control.field_edited("control_type", "link")
            self.written = self.map.drawn(control, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should draw the control with its new type"):
            expect(self.map.controls()).to(contain(("Browse", "link")))

    with context("a control removed"):
        with before.all:
            self.map = _DrawnMap()
            control = self.map.node("Control", "Browse")
            change = _kept(control, _change(control, "remove", {}))
            control.removed()
            self.written = self.map.drawn(control, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should take the control out of the drawing"):
            expect([name for name, _type in self.map.controls()]).to(equal(["Products"]))

    with context("a control added"):
        with before.all:
            self.map = _DrawnMap()
            region = self.map.node("Region", "product list")
            region.added("Control", "Checkout Now", fields={"control_type": "button"})
            self.written = self.map.drawn(region, _change(region, "new_control", {"name": "Checkout Now", "control_type": "button"}))

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should draw the control in its region"):
            expect(self.map.controls()).to(contain(("Checkout Now", "button")))

    # Card f7bd13ba6cb7 (issue #184): a move was passed by every drawing, so a region drew its controls in their old order.
    with context("a control moved before another"):
        with before.all:
            self.map = _DrawnMap()
            control, other = self.map.node("StoryDemoControl", "Products"), self.map.node("Control", "Browse")
            control.moved_before(other)
            self.written = self.map.drawn(control, _change(control, "move_before", {"other": other.path}))

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should draw the control before the other in its region"):
            expect([name for name, _ in self.map.controls()]).to(equal(["Products", "Browse"]))

    with context("a screen a transition joins renamed"):
        with before.all:
            self.map = _DrawnMap()
            screen = self.map.node("Screen", "Cart")
            change = _kept(screen, _change(screen, "rename", {"name": "Basket"}))
            inspect.unwrap(Screen.rename)(screen, "Basket")
            self.written = self.map.drawn(screen, change)

        with it("should be drawn"):
            expect(self.written).to(be_true)

        with it("should draw the transition's arrow once, to the screen under its new name"):
            expect([(transition.from_name, transition.to_name) for transition in self.map.read_back.transitions]).to(equal([("Catalog", "Basket")]))
