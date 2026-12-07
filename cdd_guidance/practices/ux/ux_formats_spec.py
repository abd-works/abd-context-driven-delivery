"""UX's formats take a render's maps from the knowledge graph: a UX map file the graph's reading read, such as the UX
context or a board, is rendered from the map the reading keeps of it, and a render written over a UX map file the graph
read keeps what that file holds by the map the reading keeps of it, so neither file is parsed again by the render."""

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
_UX_CONTEXT = "# UX context\n\nScope: Browse Books\n\n## Invariants\n- A Book has one price.\n\n## Notes\n- Checkout is one page.\n"
_PERSONS_LINK = "[View Book](story_tests/shop/view_book_story.test.md#story-view-book)"


def bookshop() -> UxMap:
    """Book Details, whose region Add To Cart holds Quantity, each with the identity ux.json writes it with."""
    ux_map = UxMap.create("Bookshop")
    details = Screen("Book Details", 0)
    details.identity = "sc-bk0001"
    region = Region("Add To Cart", 0)
    region.identity = "re-bk0002"
    quantity = Control("Quantity", 0)
    quantity.identity = "co-bk0003"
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
        self.formats = Ux(fidelity="ia").formats
        self.fixture = RuleFixture(Ux, {_CONTEXT: _UX_CONTEXT, _BOARD: board_a_person_worked_on()})
        self.reading = self.fixture.practice.reading

    with context("rendering the UX context the graph read"):
        with it("should take the map the knowledge graph holds of it"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _CONTEXT])).to(equal(True))

        with it("should write what its text writes"):
            drawn = self.formats.drawn_in(self.reading.graph, [self.fixture.root / _CONTEXT])
            from_graph = self.formats.render(RenderRequest(Format("markdown"), _UX_CONTEXT, Format("markdown"), drawn=drawn)).content
            from_text = self.formats.render(RenderRequest(Format("markdown"), _UX_CONTEXT, Format("markdown"))).content
            expect(from_graph).to(equal(from_text))

    with context("rendering a board the graph read"):
        with it("should take the map the knowledge graph holds of it, though it is a drawing"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.fixture.root / _BOARD])).to(equal(True))

        with it("should take the screens the board draws"):
            drawn = self.formats.drawn_in(self.reading.graph, [self.fixture.root / _BOARD])
            expect([screen.name for screen in drawn.screens]).to(equal(["Book Details"]))

    with context("rendering a markdown file that is no UX map"):
        with it("should read the file itself"):
            expect(self.formats.draws_from_graph(Format("drawio"), [Path("README.md")])).to(equal(False))

    with context("rendering a UX context changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(Ux, {_CONTEXT: _UX_CONTEXT})
            self.formats.drawn_in(fixture.practice.reading.graph, [fixture.root / _CONTEXT])
            (fixture.root / _CONTEXT).write_text(_UX_CONTEXT + "- The shop ships worldwide.\n", encoding="utf-8")
            self.drawn = self.formats.drawn_in(fixture.practice.reading.graph, [fixture.root / _CONTEXT])

        with it("should take the map the file holds now"):
            expect(self.drawn.context.notes).to(equal(["Checkout is one page.", "The shop ships worldwide."]))

    with context("rendering a mockup onto a board the graph read"):
        with before.all:
            board = self.fixture.root / _BOARD
            self.held = self.formats.drawn_in(self.reading.graph, [board])
            previous = board.read_text(encoding="utf-8")
            request = RenderRequest(Format("whiteboard"), bookshop(), held=self.held, previous=previous)
            self.rendered = WhiteboardUxMap.create().parse(self.formats.render(request).content)

        with it("should keep the story the person wrote on a card, from the map the graph holds of the board"):
            expect(self.rendered.find_screen("Book Details").regions[0].controls[0].story_keys).to(equal([_PERSONS_LINK]))

        with it("should hand the adapter the map the graph holds of the board"):
            expect(RenderRequest(Format("whiteboard"), held=self.held).written.held).to(equal(self.held))

    with context("rendering onto a UX context with no knowledge graph"):
        with it("should read the file written over itself"):
            rendered = MarkdownUxMap.create().render(MarkdownUxMap.create().parse(_UX_CONTEXT), Written(_UX_CONTEXT))
            expect(rendered).to(equal(_UX_CONTEXT))

    with context("rendering onto a file the graph holds no map of"):
        with it("should hand the adapter no map"):
            expect(RenderRequest(Format("whiteboard"), previous="{}").written.held).to(be_none)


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
        formats = Ux(fidelity="mockup").formats
        self.json = canvas_map()
        self.back = {}
        for drawn_in in ("drawio", "whiteboard"):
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
            expect(_canvas_facts(self.back["whiteboard"])).to(equal(_CANVAS_FACTS))

        with it("should keep the map's name and scope"):
            expect((self.back["whiteboard"].name, self.back["whiteboard"].scope)).to(equal(("Shop", "Buy Books")))

        with it("should keep each screen's view, state, prototype, image and description"):
            expect(_screen_facts(self.back["whiteboard"])).to(equal(_SCREEN_FACTS))

        with it("should keep each control's states, the field it is bound to and the property it shows"):
            expect(_control_facts(self.back["whiteboard"])).to(equal((["empty", "full"], "line.quantity", _QUANTITY_PROPERTY)))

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


def _quantity_facts_of(ux_map: UxMap, screen: str, control: str) -> tuple:
    found = ux_map.find_screen(screen).regions[0].controls[0]
    return found.name, found.states, found.bound_field


def _drawio_renamed(drawn: str) -> str:
    """The drawing with Cart renamed Basket and its Quantity control relabelled Amount, as a person does in draw.io."""
    return drawn.replace('value="Cart"', 'value="Basket"').replace('value="Quantity"', 'value="Amount"')


def _whiteboard_renamed(drawn: str) -> str:
    """The board with Cart renamed Basket and its Quantity card renamed Amount, as a person does on the board."""
    return re.sub(r'("text":\s*)"Cart"', r'\1"Basket"', drawn).replace("**Quantity**", "**Amount**")


# Exploratory testing, wren-08: a screen renamed in a drawing or on a board lost its view, state, prototype and image,
# because the map's nodes carried no identity for the drawing to keep. ux.json gives each node one when it is first
# written, so a rename anywhere is matched by identity, never by name.
with description("UX's formats rendering back over its ux.json a screen and a control renamed in a drawing") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats
        json_text = canvas_map()
        self.back = {
            "drawio": _renamed_and_back(formats, "drawio", json_text, _drawio_renamed),
            "whiteboard": _renamed_and_back(formats, "whiteboard", json_text, _whiteboard_renamed),
        }

    with context("drawn in drawio"):
        with it("should keep the renamed screen's view, state, prototype, image and description, by its identity"):
            expect(_screen_facts_of(self.back["drawio"], "Basket")).to(equal(_SCREEN_FACTS))

        with it("should keep the renamed control's states and bound field, by its identity"):
            expect(_quantity_facts_of(self.back["drawio"], "Basket", "Amount")).to(equal(("Amount", ["empty", "full"], "line.quantity")))

    with context("drawn in whiteboard"):
        with it("should keep the renamed screen's view, state, prototype, image and description, by its identity"):
            expect(_screen_facts_of(self.back["whiteboard"], "Basket")).to(equal(_SCREEN_FACTS))

        with it("should keep the renamed control's states and bound field, by its identity"):
            expect(_quantity_facts_of(self.back["whiteboard"], "Basket", "Amount")).to(equal(("Amount", ["empty", "full"], "line.quantity")))


def _without_identities(json_text: str) -> str:
    """json_text as a map written before UX nodes carried identities: every part's identity left empty."""
    ux_map = JsonUxMap.create().parse(json_text)
    for part in ux_map.written_parts:
        part.identity = ""
    return json.dumps(ux_map.document(), indent=2) + "\n"


def _identities_of(ux_map: UxMap) -> list[tuple[str, str]]:
    return [(screen.name, screen.identity) for screen in ux_map.screens]


# wren-08 follow-up, decided by the person: nothing matches a UX node by its name. A drawing made before the map carried
# identities takes them the next time it is rendered from ux.json, which draws it again whole.
with description("UX's formats rendering ux.json over a drawing made before the map had identities") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats
        json_text = canvas_map()
        self.json = JsonUxMap.create().parse(json_text)
        self.drawn = {}
        for drawn_in, adapter in (("drawio", DrawioUxMap), ("whiteboard", WhiteboardUxMap)):
            old = formats.render(RenderRequest(Format(drawn_in), _without_identities(json_text), Format("json"))).content
            again = formats.render(RenderRequest(Format(drawn_in), json_text, Format("json"), previous=old)).content
            self.drawn[drawn_in] = adapter.create().parse(again)

    with context("drawn in drawio"):
        with it("should draw each screen once, carrying the identity ux.json holds for it"):
            expect(_identities_of(self.drawn["drawio"])).to(equal(_identities_of(self.json)))

    with context("drawn in whiteboard"):
        with it("should draw each screen once, carrying the identity ux.json holds for it"):
            expect(_identities_of(self.drawn["whiteboard"])).to(equal(_identities_of(self.json)))


with description("UX's formats rendering back over its ux.json a drawing whose screen carries no identity") as self:
    with before.all:
        formats = Ux(fidelity="mockup").formats
        json_text = canvas_map()
        self.json = JsonUxMap.create().parse(json_text)
        drawn = formats.render(RenderRequest(Format("drawio"), json_text, Format("json"))).content
        renamed = _drawio_renamed(re.sub(r"uxIds?=[^;]*;", "", drawn))
        self.back = JsonUxMap.create().parse(formats.render(RenderRequest(Format("json"), renamed, Format("drawio"), previous=json_text)).content)

    with it("should make it a new screen, not the screen of ux.json it was named after"):
        expect(self.back.find_screen("Basket").identity).not_to(equal(self.json.find_screen("Cart").identity))

    with it("should give it none of the facts ux.json holds for another screen"):
        expect(_screen_facts_of(self.back, "Basket")).to(equal(("", {}, "", "", "")))

    with context("named as a screen of ux.json"):
        with before.all:
            formats = Ux(fidelity="mockup").formats
            json_text = canvas_map()
            drawn = formats.render(RenderRequest(Format("drawio"), json_text, Format("json"))).content
            unmarked = re.sub(r"uxIds?=[^;]*;", "", drawn)
            self.same_name = JsonUxMap.create().parse(formats.render(RenderRequest(Format("json"), unmarked, Format("drawio"), previous=json_text)).content)
            self.held = JsonUxMap.create().parse(json_text)

        with it("should make it a new screen, not found by its name"):
            expect(self.same_name.find_screen("Cart").identity).not_to(equal(self.held.find_screen("Cart").identity))
