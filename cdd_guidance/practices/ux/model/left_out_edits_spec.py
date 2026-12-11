"""An edit of a UX map's node, made in its JSON document, and each other format of the map: a format that leaves out the
one fact the edit changes, as a drawing leaves out every interaction, passes it, every format deciding so alike
(``PersistentNode.edit_left_out_by``); a format of another fidelity that holds the fact but places the node in no
file, as a mockup's page carries a map of its own, has nothing to write (card f7bd13ba6cb7, issue #184: every format
beside the JSON document refused a pair set on a screen's interaction, so the change waited in the log and every later
change waited behind it)."""

import inspect
import json
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
from harness.graph.edit_write import EditWrite
from harness.graph.rule_fixture import RuleFixture

_MAP_FILE = "ux/ux.json"
_PAGE_FILE = "ux/ordering.html"
_MAP = JsonUxMap().parse((Path(__file__).resolve().parent / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8"))
_SCENARIO = "place-new-order/browse-product-catalog/products-are-listed"
_OPENS = f"[Browse Product Catalog › Products are listed › the Customer opens the catalog](#{_SCENARIO}/step-1)"
_PICKS = f"[Browse Product Catalog › Products are listed › the Customer selects a Product](#{_SCENARIO}/step-5)"
_CHOSEN = f"[Browse Product Catalog › Products are listed › the Product is chosen](#{_SCENARIO}/step-6)"


class _MapWithPage:
    """The ordering map's JSON document and its mockup's page, each carrying the map, in a project of their own, read
    into the knowledge graph by the UX practice."""

    def __init__(self) -> None:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: _MAP.save(), _PAGE_FILE: HtmlUxMap().copy_of(_MAP).save()})
        self.nodes = self.fixture.practice.reading.in_graph

    def node(self, node_type: str, name: str):
        return next(node for node in self.nodes.nodes() if node.type == node_type and node.name == name and node.source.file == _MAP_FILE)

    def change(self, node, operation: str, **arguments) -> NodeChange:
        """The change the tool operation makes on node, called with arguments, as the change log keeps it."""
        called = {key: value if isinstance(value, str) else json.dumps(value) for key, value in arguments.items()}
        return NodeChange("ux", node.path, _MAP_FILE, operation, called, node_name=node.name)

    def page_interactions(self) -> list[dict]:
        """The name and pair of each interaction the page's map writes on the Catalog screen."""
        screen = next(each for each in HtmlUxMap().parse((self.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")).screens if each.name == "Catalog")
        return [{"name": each.name, "pair": each.step_pair} for each in screen.interactions]


with description("an edit of a UX map's node, made in its JSON document"):
    with context("with a screen's interaction given another pair"):
        with before.all:
            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            self.edit = self.map.change(screen, "set_interaction_pair", interaction="open catalog", when=_PICKS, thens=[_CHOSEN])
            self.screen = screen

        with it("should be passed by the drawing, which draws no interaction"):
            expect(self.screen.edit_left_out_by("drawio", self.edit)).to(be_true)

        with it("should be passed by the board, which draws no interaction"):
            expect(self.screen.edit_left_out_by("whiteboard", self.edit)).to(be_true)

        with it("should not be passed by the mockup's page, which holds the map's interactions"):
            expect(self.screen.edit_left_out_by("html", self.edit)).to(be_false)

    with context("with a control's label edited"):
        with before.all:
            self.map = _MapWithPage()
            self.control = self.map.node("Control", "Browse")
            self.edit = self.map.change(self.control, "edit_field", field="label", text="Browse all")

        with it("should be passed by the board, which draws no control's label"):
            expect(self.control.edit_left_out_by("whiteboard", self.edit)).to(be_true)

        with it("should not be passed by the drawing, which draws the label"):
            expect(self.control.edit_left_out_by("drawio", self.edit)).to(be_false)

    with context("with a control moved before another"):
        with before.all:
            self.map = _MapWithPage()
            self.control = self.map.node("StoryDemoControl", "Products")
            self.edit = self.map.change(self.control, "move_before", other=self.map.node("Control", "Browse").path)

        with it("should be passed by the board, which keeps each card where it was placed"):
            expect(self.control.edit_left_out_by("whiteboard", self.edit)).to(be_true)

        with it("should not be passed by the drawing, whose region lists its controls in their order"):
            expect(self.control.edit_left_out_by("drawio", self.edit)).to(be_false)

        with it("should be drawn again in the drawing"):
            expect(self.control.writes_edit_in("drawio", "move_before")).to(equal(EditWrite.DRAWN_AGAIN))

    with context("with a screen renamed"):
        with before.all:
            self.map = _MapWithPage()
            self.screen = self.map.node("Screen", "Catalog")
            self.edit = self.map.change(self.screen, "rename", name="Shop")

        with it("should be passed by no format, a rename changing more than one fact"):
            expect([self.screen.edit_left_out_by(format, self.edit) for format in ("drawio", "whiteboard", "html")]).to(equal([False, False, False]))


with description("an edit made in a UX map's JSON document, beside a mockup's page that carries a map of its own"):
    with context("with a screen's interaction given another pair"):
        with before.all:
            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            self.page = self.map.page_interactions()
            self.written = screen.lines_written_in("html", self.map.change(screen, "set_interaction_pair", interaction="open catalog", when=_PICKS, thens=[_CHOSEN]))

        with it("should be passed by the page, which places the edited screen nowhere"):
            expect(self.written).to(be_true)

        with it("should leave the page's interactions as they were"):
            expect(self.map.page_interactions()).to(equal(self.page))

    with context("with a screen's interaction taken out"):
        with before.all:
            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            inspect.unwrap(Screen.remove_interaction)(screen, "open catalog")
            self.written = screen.lines_written_in("html", self.map.change(screen, "remove_interaction", interaction="open catalog"))

        with it("should be passed by the page"):
            expect(self.written).to(be_true)

    with context("with an interaction added to a screen"):
        with before.all:
            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            self.written = screen.lines_written_in("html", self.map.change(screen, "new_interaction", name="pick a product", when=_PICKS, thens=[_CHOSEN]))

        with it("should be passed by the page"):
            expect(self.written).to(be_true)

    with context("with a screen added to the map"):
        with before.all:
            self.map = _MapWithPage()
            ux_map = next(node for node in self.map.nodes.nodes() if node.type == "UxMap" and node.source.file == _MAP_FILE)
            self.page = (self.map.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")
            self.written = ux_map.lines_written_in("html", self.map.change(ux_map, "new_screen", name="Checkout"))

        with it("should be passed by the page, which places the map nowhere"):
            expect(self.written).to(be_true)

        with it("should leave the page as it was"):
            expect((self.map.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")).to(equal(self.page))

    with context("with a screen's stories moved to another screen"):
        with before.all:
            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            self.page = (self.map.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")
            self.written = screen.lines_written_in("html", self.map.change(screen, "move_shown_to", other="Cart", shown=[]))

        with it("should be passed by the page, which places the screen nowhere"):
            expect(self.written).to(be_true)

        with it("should leave the page as it was"):
            expect((self.map.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")).to(equal(self.page))

    with context("with a screen removed that the graph no longer holds, its removal replayed from the log"):
        with before.all:
            from cdd_guidance.practices.ux.model.json.nodes import JsonScreen
            from harness.agent_tools.tool_call import ToolCall

            self.map = _MapWithPage()
            screen = self.map.node("Screen", "Catalog")
            removal = NodeChange("cdd_guidance.practices.ux.model.json.nodes.JsonScreen", screen.path, _MAP_FILE, "remove", {}, node_name=screen.name, practice="ux")
            graph = self.map.fixture.practice.reading.graph
            self.replayed = lambda format: JsonScreen.removal_replayed_in(graph, removal, format, ToolCall({}, self.map.fixture.root))

        with it("should be written in the UX context's markdown, which holds no screen (issue #200)"):
            expect(self.replayed("markdown")).to(be_true)
