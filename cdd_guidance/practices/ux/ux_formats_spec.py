"""UX's formats take a render's maps from the knowledge graph only for the UX map, ux.json, the current format of UX's
map fidelities (CDR 0006): a render of ux.json draws the map the reading keeps of it, and a render written over it keeps
what it holds by that map. A board, a drawing and the UX context are render formats the graph holds nothing of, so a
render of one, or over one, reads the file itself."""

import json
import re
from pathlib import Path

from expects import be_none, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.drawio.nodes import DrawioUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest, Written
from harness.markdown.format import Format

_CONTEXT = "ux/.context/ux-context.md"
_BOARD = "ux/.context/ux-map.whiteboard"
_MAP = "ux/.context/ux.json"
_UX_CONTEXT = "# UX context\n\nScope: Browse Books\n\n## Invariants\n- A Book has one price.\n\n## Notes\n- Checkout is one page.\n"
_PERSONS_LINK = "[View Book](#shop/view-book)"


def bookshop() -> UxMap:
    """Book Details, whose region Add To Cart holds Quantity, each at its path."""
    ux_map = UxMap.create("Bookshop")
    details = Screen("Book Details", 0)
    region = Region("Add To Cart", 0)
    quantity = Control("Quantity", 0)
    region.append_control(quantity)
    details.append_region(region)
    ux_map.append_screen(details)
    return ux_map


def board_a_person_worked_on() -> str:
    """The bookshop's board, with a story a person wrote on the Quantity card."""
    held = bookshop()
    held.find_screen("Book Details").regions[0].controls[0].show_story(_PERSONS_LINK)
    return WhiteboardUxMap.create().render(held)


with description("UX's formats") as self:
    with before.all:
        self.fixture = RuleFixture(Ux, {_CONTEXT: _UX_CONTEXT, _BOARD: board_a_person_worked_on(), _MAP: JsonUxMap.create().render(bookshop())})
        self.formats = self.fixture.practice.formats
        self.reading = self.fixture.practice.reading

    with context("rendering the UX map the graph read"):
        with it("should take the map the knowledge graph holds of it"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _MAP])).to(equal(True))

        with it("should take the screens the map holds"):
            drawn = self.formats.drawn_in(self.reading.graph, [self.fixture.root / _MAP])
            expect([screen.name for screen in drawn.screens]).to(equal(["Book Details"]))

        with it("should keep what a render written over it holds by the map the graph holds"):
            expect(self.formats.graph_holds_whole_model([self.fixture.root / _MAP])).to(equal(True))

    with context("rendering a board"):
        with it("should read the board itself, never the graph"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.fixture.root / _BOARD])).to(equal(False))

        with it("should find no map of it in the graph"):
            expect(self.formats.drawn_in(self.reading.graph, [self.fixture.root / _BOARD])).to(be_none)

        with it("should read a render written over it from the board itself"):
            expect(self.formats.graph_holds_whole_model([self.fixture.root / _BOARD])).to(equal(False))

    with context("rendering the UX context"):
        with it("should read the file itself, never the graph"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _CONTEXT])).to(equal(False))

    with context("rendering a markdown file that is no UX map"):
        with it("should read the file itself"):
            expect(self.formats.draws_from_graph(Format("drawio"), [Path("README.md")])).to(equal(False))

    with context("rendering a mockup onto a board a person worked on"):
        with before.all:
            previous = (self.fixture.root / _BOARD).read_text(encoding="utf-8")
            request = RenderRequest(Format("claude_artifact"), bookshop(), previous=previous)
            self.rendered = WhiteboardUxMap.create().parse(self.formats.at("ia").render(request).content)

        with it("should keep the story the person wrote on a card, read from the board"):
            expect(self.rendered.find_screen("Book Details").regions[0].controls[0].story_keys).to(equal([_PERSONS_LINK]))

    with context("rendering onto a UX context with no knowledge graph"):
        with it("should read the file written over itself"):
            rendered = MarkdownUxMap.create().render(MarkdownUxMap.create().parse(_UX_CONTEXT), Written(_UX_CONTEXT))
            expect(rendered).to(equal(_UX_CONTEXT))

    with context("rendering onto a file the graph holds no map of"):
        with it("should hand the adapter no map"):
            expect(RenderRequest(Format("claude_artifact"), previous="{}").written.held).to(be_none)


# The property Quantity shows, as a mockup links it: the term its name, the link its class's heading.
_QUANTITY_PROPERTY = "[quantity](../.context/domain-model.md#line-entity)"


def canvas_map() -> str:
    """ux.json of a map that names what the story canvas draws its screens with: its theme, its prototype screen and its
    production views, and Cart's view, state, prototype and image, with Cart's description and a control's states."""
    ux_map = UxMap.create("Shop")
    ux_map.scope = "Buy Books"
    ux_map.theme = "shop-dark"
    ux_map.prototype_screen = {"component": "screens/Prototype.tsx", "needs": ["screens/look.css"]}
    ux_map.production_views = {"bundle": "src/canvas-views.tsx", "folder": "shop", "namespace": "Shop"}
    cart = Screen("Cart", 0)
    cart.description = "The lines the customer is buying"
    cart.view, cart.state = "CartScreen", {"lines": 2}
    cart.prototype, cart.image = "screens/cart.dc.html", "screens/cart.png"
    region = Region("Lines", 0)
    quantity = Control("Quantity", 0)
    quantity.control_type, quantity.states, quantity.bound_field = "number", ["empty", "full"], "line.quantity"
    quantity.bound_property = _QUANTITY_PROPERTY
    region.append_control(quantity)
    cart.append_region(region)
    ux_map.append_screen(cart)
    return JsonUxMap.create().render(ux_map)


_CANVAS_FACTS = ("shop-dark", {"component": "screens/Prototype.tsx", "needs": ["screens/look.css"]},
                 {"bundle": "src/canvas-views.tsx", "folder": "shop", "namespace": "Shop"})
_SCREEN_FACTS = ("CartScreen", {"lines": 2}, "screens/cart.dc.html", "screens/cart.png", "The lines the customer is buying")


def _canvas_facts(ux_map: UxMap) -> tuple:
    return ux_map.theme, ux_map.prototype_screen, ux_map.production_views


def _screen_facts(ux_map: UxMap) -> tuple:
    return _screen_facts_of(ux_map, "Cart")


def _screen_facts_of(ux_map: UxMap, name: str) -> tuple:
    screen = ux_map.find_screen(name)
    return screen.view, screen.state, screen.prototype, screen.image, screen.description


def _control_facts(ux_map: UxMap) -> tuple:
    quantity = ux_map.find_screen("Cart").regions[0].controls[0]
    return quantity.states, quantity.bound_field, quantity.bound_property


with description("UX's formats rendering a drawn map back over its ux.json") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats.at("ia")  # the Claude artifact the IA draws: its whiteboard
        self.json = canvas_map()
        self.back = {}
        for drawn_in in ("drawio", "claude_artifact"):
            drawn = formats.render(RenderRequest(Format(drawn_in), self.json, Format("json"))).content
            self.back[drawn_in] = JsonUxMap.create().parse(formats.render(RenderRequest(Format("json"), drawn, Format(drawn_in))).content)
        context_file = formats.render(RenderRequest(Format("markdown"), self.json, Format("json"))).content
        self.back["markdown"] = JsonUxMap.create().parse(
            formats.render(RenderRequest(Format("json"), context_file, Format("markdown"), previous=self.json)).content)

    with context("drawn in drawio"):
        with it("should keep the map's theme, prototype screen and production views"):
            expect(_canvas_facts(self.back["drawio"])).to(equal(_CANVAS_FACTS))

        with it("should keep the map's name and scope"):
            expect((self.back["drawio"].name, self.back["drawio"].scope)).to(equal(("Shop", "Buy Books")))

        with it("should keep each screen's view, state, prototype, image and description"):
            expect(_screen_facts(self.back["drawio"])).to(equal(_SCREEN_FACTS))

        with it("should keep each control's states, the field it is bound to and the property it shows"):
            expect(_control_facts(self.back["drawio"])).to(equal((["empty", "full"], "line.quantity", _QUANTITY_PROPERTY)))

    with context("drawn in whiteboard"):
        with it("should keep the map's theme, prototype screen and production views"):
            expect(_canvas_facts(self.back["claude_artifact"])).to(equal(_CANVAS_FACTS))

        with it("should keep the map's name and scope"):
            expect((self.back["claude_artifact"].name, self.back["claude_artifact"].scope)).to(equal(("Shop", "Buy Books")))

        with it("should keep each screen's view, state, prototype, image and description"):
            expect(_screen_facts(self.back["claude_artifact"])).to(equal(_SCREEN_FACTS))

        with it("should keep each control's states, the field it is bound to and the property it shows"):
            expect(_control_facts(self.back["claude_artifact"])).to(equal((["empty", "full"], "line.quantity", _QUANTITY_PROPERTY)))

    with context("drawn in markdown"):
        with it("should keep the map's theme, prototype screen and production views"):
            expect(_canvas_facts(self.back["markdown"])).to(equal(_CANVAS_FACTS))

        with it("should keep the map's name and scope"):
            expect((self.back["markdown"].name, self.back["markdown"].scope)).to(equal(("Shop", "Buy Books")))

        with it("should keep each screen's view, state, prototype, image and description"):
            expect(_screen_facts(self.back["markdown"])).to(equal(_SCREEN_FACTS))

        with it("should keep each control's states, the field it is bound to and the property it shows"):
            expect(_control_facts(self.back["markdown"])).to(equal((["empty", "full"], "line.quantity", _QUANTITY_PROPERTY)))


def _renamed_and_back(formats, drawn_in: str, json_text: str, renamed) -> UxMap:
    """json_text drawn in drawn_in, changed there by renamed, and rendered back over json_text."""
    drawn = renamed(formats.render(RenderRequest(Format(drawn_in), json_text, Format("json"))).content)
    return JsonUxMap.create().parse(formats.render(RenderRequest(Format("json"), drawn, Format(drawn_in))).content)


def _drawio_renamed(drawn: str) -> str:
    """The drawing with Cart renamed Basket and its Quantity control relabelled Amount, as a person does in draw.io."""
    return drawn.replace('value="Cart"', 'value="Basket"').replace('value="Quantity"', 'value="Amount"')


def _whiteboard_renamed(drawn: str) -> str:
    """The board with Cart renamed Basket and its Quantity card renamed Amount, as a person does on the board."""
    return re.sub(r'("text":\s*)"Cart"', r'\1"Basket"', drawn).replace("**Quantity**", "**Amount**")


# A rename is a move: a screen renamed in a drawing or on a board is a screen at another path, a new screen, which takes
# none of the facts ux.json holds for the screen at its old path; nothing matches a UX node by its words.
with description("UX's formats rendering back over its ux.json a screen and a control renamed in a drawing") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats.at("ia")  # the Claude artifact the IA draws: its whiteboard
        json_text = canvas_map()
        self.back = {
            "drawio": _renamed_and_back(formats, "drawio", json_text, _drawio_renamed),
            "claude_artifact": _renamed_and_back(formats, "claude_artifact", json_text, _whiteboard_renamed),
        }

    with context("drawn in drawio"):
        with it("should make the renamed screen a new screen, holding none of the facts of the screen at its old path"):
            expect(_screen_facts_of(self.back["drawio"], "Basket")).to(equal(("", {}, "", "", "")))

    with context("drawn in whiteboard"):
        with it("should make the renamed screen a new screen, holding none of the facts of the screen at its old path"):
            expect(_screen_facts_of(self.back["claude_artifact"], "Basket")).to(equal(("", {}, "", "", "")))


with description("UX's formats rendering back over its ux.json a drawing whose screens keep their names") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats.at("ia")  # the Claude artifact the IA draws: its whiteboard
        json_text = canvas_map()
        self.json = JsonUxMap.create().parse(json_text)
        self.back = {}
        for drawn_in in ("drawio", "claude_artifact"):
            drawn = formats.render(RenderRequest(Format(drawn_in), json_text, Format("json"))).content
            again = formats.render(RenderRequest(Format(drawn_in), json_text, Format("json"), previous=drawn)).content
            self.back[drawn_in] = JsonUxMap.create().parse(
                formats.render(RenderRequest(Format("json"), again, Format(drawn_in), previous=json_text)).content)

    with context("drawn in drawio"):
        with it("should draw each screen once"):
            expect([screen.name for screen in self.back["drawio"].screens]).to(equal([screen.name for screen in self.json.screens]))

        with it("should keep each screen's view, state, prototype, image and description, found at its path"):
            expect(_screen_facts_of(self.back["drawio"], "Cart")).to(equal(_SCREEN_FACTS))

    with context("drawn in whiteboard"):
        with it("should draw each screen once"):
            expect([screen.name for screen in self.back["claude_artifact"].screens]).to(equal([screen.name for screen in self.json.screens]))

        with it("should keep each screen's view, state, prototype, image and description, found at its path"):
            expect(_screen_facts_of(self.back["claude_artifact"], "Cart")).to(equal(_SCREEN_FACTS))
