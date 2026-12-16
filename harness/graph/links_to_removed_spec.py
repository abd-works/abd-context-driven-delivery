"""A node a node tool removes, with every node under it, takes every link that reaches one of them out of the file that
holds it, in the same edit, whatever practice holds the link (the person, 2026-12-15: "you remove a node, you remove
its edges. FULL STOP", and "you remove its children, you remove the children's edges. FULL STOP"). Before card
0b14034d3d3b a removal left each link in another file naming a node nobody held, and a UX screen a nav component linked
could not be removed at all."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

from expects import be_empty, contain, equal, expect, raise_error
from mamba import after, before, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.links_to_removed import LinksToRemoved
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import DETAILS, LISTED, OPENS, PICKS, SCENARIO, ShopProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import FILES as SHOP_FILES, TOOLSETS as UX_TOOLSETS  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE as SHOP_MAP  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_UX = "cdd_guidance.practices.ux.model.nodes"
_DDD = "cdd_guidance.practices.ddd.model"
_CODE = "cdd_guidance.practices.clean_engineering.model.base_class_model"
_SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
_UX_FILE = "ux/ux.json"
_MODEL = ".context/domain-model.md"
_STORY = "sell-books/fill-cart/add-book-to-cart"
_ADD_ONE, _ADD_TWO = f"{_STORY}/add-one-book", f"{_STORY}/add-two-books"
_MODEL_TEXT = """# Domain Model

## Ordering | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
+ << composition >> lines: CartLine[]
----
+ addBook(bookId: BookId): CartLine

#### CartLine <<Value Object>>

------
+ quantity: int
"""
_CART_LINE = "[CartLine](../../../.context/domain-model.md#cartline-value-object)"
_CART = "[Cart](../../../.context/domain-model.md#cart-aggregate-root-entity)"
_FILES = {
    MAP_FILE: "# (E) Sell Books\n## (E) Fill Cart\n### (S) Customer --> Add Book To Cart\n",
    _MODEL: _MODEL_TEXT,
    _SCENARIOS: (
        "# Sub-epic: Fill Cart\n\n## Story: Add Book To Cart\n\n"
        f"### Scenario: Add one book\n\n*Given* an empty {_CART}\n*When* the Customer adds a book\n*Then* the cart holds one {_CART_LINE}\n\n"
        "### Scenario: Add two books\n\n*Given* an empty cart\n*When* the Customer adds two books\n*Then* the cart holds two lines\n"
    ),
    _UX_FILE: json.dumps({"name": "shop", "screens": [{
        "type": "Screen", "name": "Cart", "slug": "cart", "regions": [],
        "shows": [f"[Add Book To Cart](#{_STORY})"],
        "shows_scenarios": [f"[Add Book To Cart › Add one book](#{_ADD_ONE})", f"[Add Book To Cart › Add two books](#{_ADD_TWO})"],
    }]}, indent=2),
}
_TERM_LINE = "[CartLine](../.context/domain-model.md#cartline-value-object)"
_TERM_CART = "[Cart](../.context/domain-model.md#cart-aggregate-root-entity)"
_BOUND = "[quantity](../.context/domain-model.md#cartline-value-object)"
_LINKED_FROM_UX = {**_FILES, _UX_FILE: json.dumps({"name": "shop", "screens": [{
    "type": "Screen", "name": "Cart", "slug": "cart", "domain_terms": [_TERM_CART, _TERM_LINE],
    "shows": [f"[Add Book To Cart](#{_STORY})"],
    "regions": [{"type": "Region", "name": "Lines", "controls": [
        {"type": "StoryDemoControl", "name": "Quantity", "control_type": "bound-list", "bound_property": _BOUND, "set_input": "quantity"},
    ]}],
}]}, indent=2)}
_TOOLSETS = (
    f"{_UX}:Screen",
    f"{_DDD}.building_blocks:DomainClass",
    f"{_DDD}.nodes:Aggregate",
    f"{_DDD}.nodes:BoundedContext",
)
# Two bounded contexts, the Order aggregate of one integrating with the Book aggregate of the other: the context mapping
# the graph works out from that integration leads to Book.
_INTEGRATED = {**_FILES, _MODEL: f"""{_MODEL_TEXT}
### Order

#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId

Integrations:
  - → [Catalogue · Book](#book)
    pattern: customer-supplier

## Catalogue | custom

### Book

#### Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
"""}
_CODE_MODEL = "tools/.context/tools-model.md"
# A class GivenAnswer that names the class Queue as its base, the type of a composition it holds and its return type.
_CODE_FILES = {
    **_FILES,
    "tools/.context/module-context.md": "# tools\n",
    _CODE_MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n## GivenAnswer : Queue\n\nAn answer waiting to be sent.\n\n"
                 "------\n+ << composition >> queue: Queue\n----\n+ next(): Queue\n",
}


class _NamedByTheMap(LookupError):
    """What a kind's load raises for a holder its tools name by another file than the graph read it from."""


class _HeldBy:
    """A link a removal takes out, whose holder's edit fails with failure."""

    def __init__(self, failure: Exception) -> None:
        self.kind = SimpleNamespace(named_elsewhere=(_NamedByTheMap,))
        self._failure = failure

    def taken_out(self, call, graph) -> None:
        raise self._failure


def _links_taken_out(*held: _HeldBy) -> list:
    """What LinksToRemoved leaves of held, each link's edit failing as it says."""
    return LinksToRemoved(SimpleNamespace(persisted_on=SimpleNamespace(scope=SimpleNamespace(folder=".")))).taken_out(list(held))


with description("a link to a removed node whose holder's edit fails"):
    with it("should be left, with why, when the holder's kind names it by another file"):
        named_elsewhere = _NamedByTheMap("named by the story map")
        expect([failure for _, failure in _links_taken_out(_HeldBy(named_elsewhere))]).to(equal([named_elsewhere]))

    with it("should stop the removal with any other failure"):
        expect(lambda: _links_taken_out(_HeldBy(KeyError("relation")))).to(raise_error(KeyError))


def _paths_linked(text: str) -> list[str]:
    """The path each link of text names, in its order."""
    return re.findall(r"\]\(#([^)]*)\)", text)


with description("a node a node tool removes") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with description("a scenario a UX screen links, in the scenarios file"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("scenario.remove", file=_SCENARIOS, read_path=_ADD_ONE)
            self.ux = self.project.text_of(_UX_FILE)

        with it("should take the screen's link to the scenario out of the UX map"):
            expect(_paths_linked(self.ux)).to(equal([_STORY, _ADD_TWO]))

        with it("should leave the scenario's sibling linked, at the path it has now"):
            expect(self.ux).to(contain(f"(#{_ADD_TWO})"))

        with it("should keep the UX map whole JSON"):
            expect(json.loads(self.ux)["screens"][0]["name"]).to(equal("Cart"))

    with description("a DDD class a scenario's step links, in the domain model"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("domain-class.remove", file=_MODEL, read_path="ordering/cart/cart-line")
            self.scenarios = self.project.text_of(_SCENARIOS)

        with it("should take the step's link to the class out of the scenarios file"):
            expect(self.scenarios).not_to(contain("#cartline-value-object"))

        with it("should keep the step's words"):
            expect(self.scenarios).to(contain("*Then* the cart holds one CartLine"))

    with description("a DDD class whose removal is refused, a scenario's step linking it"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.refused = lambda: self.project.call_from_chat("domain-class.remove", file=_MODEL, read_path="ordering/cart/cart")

        with it("should be refused, as the only root of an aggregate that holds other classes"):
            expect(self.refused).to(raise_error(AggregateRuleBroken))

        with it("should leave the step's link to the class as it was"):
            expect(self.project.text_of(_SCENARIOS)).to(equal(_FILES[_SCENARIOS]))

    with description("a DDD aggregate whose class a scenario's step links, the class under the aggregate"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("aggregate.remove", file=_MODEL, read_path="ordering/cart")
            self.scenarios = self.project.text_of(_SCENARIOS)

        with it("should take the link to the class under it out of the scenarios file"):
            expect(self.scenarios).not_to(contain("domain-model.md#"))

    with description("a DDD aggregate another context's aggregate integrates with, a context mapping the graph works out leading to it"):
        with before.all:
            self.project = BoardsProject(_INTEGRATED, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("aggregate.remove", file=_MODEL, read_path="catalogue/book")
            self.model = self.project.text_of(_MODEL)

        with it("should take the integration that leads to it out of the other aggregate's section"):
            expect(self.model).not_to(contain("(#book)"))

        with it("should keep the aggregate that integrated with it"):
            expect(self.model).to(contain("#### Order <<Aggregate Root>> <<Entity>>"))

    with description("a Clean Engineering class another class names as its base, the type of a member and its return type"):
        with before.all:
            self.project = BoardsProject(_CODE_FILES, shown_first=_SCENARIOS, toolsets=(f"{_CODE}:OoadClass",))
            self.project.call_from_chat("ooad-class.remove", file=_CODE_MODEL, read_path="tools/queue")
            self.led_to = _led_to_from(self.project, "tools/given-answer")

        with it("should leave the class that named it leading to no node of its name, each link worked out from a name going with it"):
            expect(self.led_to).not_to(contain("Queue"))

        with it("should leave the class that named it on the graph"):
            expect(self.led_to).not_to(equal(None))

    with description("a DDD class a UX screen names as a domain term, and a Story Demo control is bound to a property of"):
        with before.all:
            self.project = BoardsProject(_LINKED_FROM_UX, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("domain-class.remove", file=_MODEL, read_path="ordering/cart/cart-line")
            self.screen = json.loads(self.project.text_of(_UX_FILE))["screens"][0]

        with it("should take the class out of the screen's domain terms"):
            expect(self.screen["domain_terms"]).to(equal([_TERM_CART]))

        with it("should take the control's link to the class's property out"):
            expect(self.screen["regions"][0]["controls"][0].get("bound_property") or "").to(equal(""))

    with description("a UX screen a nav component and a transition link, in the same map"):
        with before.all:
            self.project = ShopProject()
            self.project.server.invoke("screen.remove", {"file": SHOP_MAP, "read_path": DETAILS})
            self.map = json.loads((self.project.root / SHOP_MAP).read_text(encoding="utf-8"))

        with it("should remove the screen"):
            expect([screen["name"] for screen in self.map["screens"]]).to(equal(["Book List"]))

        with it("should take the nav component's link to it out"):
            expect([nav.get("destinations") for nav in self.map["nav_components"] if nav["name"] == "Top Nav"]).to(equal([[{"path": "book-list"}]]))

        with it("should leave no link to it anywhere in the map"):
            expect(re.findall(r'"path": "book-details"', json.dumps(self.map))).to(be_empty)

    with description("a step a UX interaction's When→Then pair links, and a control shows"):
        with before.all:
            self.scenarios = next(file for file in SHOP_FILES if file.endswith("_story.test.md"))

        with description("the When of the pair, removed"):
            with before.all:
                self.project = BoardsProject(SHOP_FILES, shown_first=self.scenarios, toolsets=UX_TOOLSETS[:-2])
                self.project.call_from_chat("step.remove", file=self.scenarios, read_path=f"{SCENARIO}/step-4")
                self.open = _control(json.loads(self.project.text_of(SHOP_MAP)), "Open")

            with it("should leave the interaction it set off carrying out no pair"):
                expect(_pair_of(self.open, "the Customer picks Dune")).to(be_empty)

        with description("a Then of the pair, one of two, removed"):
            with before.all:
                self.project = BoardsProject(SHOP_FILES, shown_first=self.scenarios, toolsets=UX_TOOLSETS[:-2])
                self.project.call_from_chat("step.remove", file=self.scenarios, read_path=f"{SCENARIO}/step-3/step-1")
                self.map = json.loads(self.project.text_of(SHOP_MAP))

            with it("should leave the pair its When and the other Then"):
                expect(_pair_of(self.map["screens"][0], "the Customer opens the list")).to(equal({"when": OPENS, "thens": [LISTED]}))

        with description("the only Then of the pair, removed"):
            with before.all:
                self.project = BoardsProject(SHOP_FILES, shown_first=self.scenarios, toolsets=UX_TOOLSETS[:-2])
                self.project.call_from_chat("step.remove", file=self.scenarios, read_path=f"{SCENARIO}/step-5")
                self.open = _control(json.loads(self.project.text_of(SHOP_MAP)), "Open")

            with it("should leave the interaction carrying out no pair, half a pair being none"):
                expect(_pair_of(self.open, "the Customer picks Dune")).to(be_empty)

            with it("should keep what the control shows of the When"):
                expect(self.open.get("step_keys")).to(equal([PICKS]))


def _led_to_from(project: BoardsProject, path: str) -> list[str] | None:
    """The name of each node an edge leads to from the Clean Engineering class at path, or from a member of it, as the
    session's graph holds it; none when the graph holds no class there."""
    practice = ToolCall({}, project.root).session.session_graph.graph.practices.opened["clean_engineering"]
    index = practice.reading.in_graph.edge_index
    held = next((node for node in practice.reading.in_graph.nodes("OoadClass") if node.path == path), None)
    if held is None:
        return None
    return [edge.child.name for node in (held, *index.direct_children(held)) for edge in index.leaving(node)]


def _control(ux_map: dict, name: str) -> dict:
    """The control called name, on any screen of ux_map."""
    return next(control for screen in ux_map["screens"] for region in screen.get("regions") or [] for control in region.get("controls") or [] if control["name"] == name)


def _pair_of(holder: dict, interaction: str) -> dict:
    """The When→Then pair the interaction called interaction of holder, a screen or control, carries out; empty when none."""
    return next(each for each in holder["interactions"] if each["name"] == interaction).get("pair") or {}
