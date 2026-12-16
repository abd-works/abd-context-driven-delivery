"""A link the schema gives only some of the node types one kind edits, and links a person changes only through their
link tools. UX's control kind edits plain controls and Story Demo controls, and only a Story Demo control writes
bound_property: a plain control's link of it is refused where every link edit is checked (*LinkEdit* ``checked``, since a
plain control's link_fields leave bound_property out), alone and in a batch, as a link the schema gives its type none of. A screen's domain_terms and a Story Demo
control's bound_property are changed by their link tools, which check them, and by no field edit; each writes the link as
the UX map writes it, to the model's heading, which a read follows: it wrote a path link no read follows, so the screen
and the control were joined to nothing (card 741197a3e3a9, from the review of card 4c3d4c306457)."""

import json
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import OPEN, ShopProject, at  # noqa: E402
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_UX = "cdd_guidance.practices.ux.model.nodes"
_DDD = "cdd_guidance.practices.ddd.model"
_UX_FILE = "ux/ux.json"
_MODEL = ".context/domain-model.md"
_SCREEN, _CONTROL = "shop/cart", "shop/cart/lines/quantity"
_REFUSED = "the ux schema gives a Control no bound_property; it gives it shows and shows_scenarios and showsSteps"
_CART = "[Cart](../.context/domain-model.md#cart-aggregate-root-entity)"
_LINE = "[CartLine](../.context/domain-model.md#cartline-value-object)"
_QUANTITY = "[quantity](../.context/domain-model.md#cartline-value-object)"
_PRICE = "[price](../.context/domain-model.md#cartline-value-object)"
_FILES = {
    MAP_FILE: "# (E) Sell Books\n## (E) Fill Cart\n### (S) Customer --> Add Book To Cart\n",
    _MODEL: (
        "# Domain Model\n\n## Ordering | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n"
        "+ cartId: CartId\n+ << composition >> lines: CartLine[]\n\n#### CartLine <<Value Object>>\n\n------\n"
        "+ quantity: int\n+ price: int\n"
    ),
    _UX_FILE: json.dumps({"name": "shop", "screens": [{
        "type": "Screen", "name": "Cart", "slug": "cart", "domain_terms": [_CART],
        "regions": [{"type": "Region", "name": "Lines", "controls": [
            {"type": "StoryDemoControl", "name": "Quantity", "control_type": "bound-list", "bound_property": _QUANTITY, "set_input": "quantity"},
        ]}],
    }]}, indent=2),
}
_TILL_FILE, _TILL = "shop/till.py", "shop/till"
# What a link to a class no model document writes under a heading is refused with: such a link has no heading to name.
_CODE_ONLY = "only code writes shop/till"
_CODE_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "cdd_guidance.practices.clean_engineering.model.base_class_model:Module", "harness.graph.graph:Graph")
_TOOLSETS = (f"{_UX}:Screen", f"{_UX}:Control", f"{_DDD}.building_blocks:DomainClass", f"{_DDD}.nodes:Aggregate", f"{_DDD}.nodes:BoundedContext")


def _joined(project: BoardsProject, relation: str, path: str) -> list[str]:
    """The path of each node the knowledge graph joins the UX node at path to by relation."""
    graph = ToolCall({}, project.root).session.graph
    node = graph.practices.named("ux").reading.in_graph.nodes_at_path(path)[0]
    return [edge.child.path for edge in graph.edges.from_parent(relation, node)]


def _failure(call) -> str:
    """How call was refused, by the failure's name and words; empty when it was not."""
    try:
        call()
    except (LookupError, ValueError) as refused:
        return f"{type(refused).__name__}: {refused}"
    return ""


with description("a link the schema gives only some of the node types a kind edits") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with description("a plain control linked by bound_property, which only a Story Demo control writes"):
        with before.all:
            self.shop = ShopProject()
            self.before = self.shop.map_text
            self.alone = self.shop.call_from_chat("control.link", {**at(OPEN), "relation": "bound_property", "target": _QUANTITY})
            self.batched = self.shop.batch_from_chat([{"tool": "control.link", "arguments": {**at(OPEN), "relation": "bound_property", "target": _QUANTITY}}])

        with it("should be refused, naming the links a control does write"):
            expect(self.alone).to(contain("LinkNotWritable", _REFUSED))

        with it("should be refused in a batch by the same check"):
            expect(json.dumps(self.batched)).to(contain(_REFUSED))

        with it("should leave the UX map as it was"):
            expect(self.shop.map_text).to(equal(self.before))

    with description("a screen and a Story Demo control whose links name the domain model"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_UX_FILE, toolsets=_TOOLSETS)
            self.project.call_from_chat("screen.link", file=_UX_FILE, read_path=_SCREEN, relation="domain_terms", target="ordering/cart/cart-line")
            self.project.call_from_chat("control.relink", file=_UX_FILE, read_path=_CONTROL, relation="bound_property", old="ordering/cart/cart-line/quantity", new="ordering/cart/cart-line/price")
            self.screen = json.loads(self.project.text_of(_UX_FILE))["screens"][0]
            self.terms_edited = _failure(lambda: self.project.call_from_chat("screen.edit_field", file=_UX_FILE, read_path=_SCREEN, field="domain_terms", text=json.dumps([_CART])))
            self.bound_edited = _failure(lambda: self.project.call_from_chat("control.edit_field", file=_UX_FILE, read_path=_CONTROL, field="bound_property", text=_QUANTITY))

        with it("should write the domain term as a link to the class's heading, as the map writes its others"):
            expect(self.screen["domain_terms"]).to(equal([_CART, _LINE]))

        with it("should join the screen to the class on the knowledge graph"):
            expect(_joined(self.project, "domain_terms", _SCREEN)).to(equal(["ordering/cart/cart", "ordering/cart/cart-line"]))

        with it("should bind the Story Demo control to another property through its link tool"):
            expect(self.screen["regions"][0]["controls"][0]["bound_property"]).to(equal(_PRICE))

        with it("should join the control to that property on the knowledge graph"):
            expect(_joined(self.project, "bound_property", _CONTROL)).to(equal(["ordering/cart/cart-line/price"]))

        with it("should refuse the screen's domain terms as a field"):
            expect(self.terms_edited).to(contain("domain_terms"))

        with it("should refuse the control's bound property as a field"):
            expect(self.bound_edited).to(contain("bound_property"))

        with it("should leave the UX map as its link tools wrote it"):
            screen = json.loads(self.project.text_of(_UX_FILE))["screens"][0]
            expect((screen["domain_terms"], screen["regions"][0]["controls"][0]["bound_property"])).to(equal(([_CART, _LINE], _PRICE)))

    with description("a screen given a domain term as the UX map writes one, a link to the class's heading"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_UX_FILE, toolsets=_TOOLSETS)
            self.project.call_from_chat("screen.link", file=_UX_FILE, read_path=_SCREEN, relation="domain_terms", target=_LINE)

        with it("should write it as given"):
            expect(json.loads(self.project.text_of(_UX_FILE))["screens"][0]["domain_terms"]).to(equal([_CART, _LINE]))

        with it("should join the screen to the class it names"):
            expect(_joined(self.project, "domain_terms", _SCREEN)).to(equal(["ordering/cart/cart", "ordering/cart/cart-line"]))

    with context("a screen linked as a domain term to a class only code writes"):
        with before.all:
            self.project = BoardsProject({**_FILES, _TILL_FILE: "class Till:\n    def total(self) -> int:\n        return 0\n"}, shown_first=_UX_FILE, toolsets=(*_TOOLSETS, *_CODE_TOOLSETS))
            self.before = self.project.text_of(_UX_FILE)
            self.alone = _failure(lambda: self.project.call_from_chat("screen.link", file=_UX_FILE, read_path=_SCREEN, relation="domain_terms", target=_TILL))
            self.batched = self.project.call_from_chat("graph.batch", edits=[{"tool": "screen.link", "arguments": {"file": _UX_FILE, "read_path": _SCREEN, "relation": "domain_terms", "target": _TILL}}])

        with it("should be refused, saying only a class a model document writes under a heading can be linked"):
            expect(self.alone).to(contain("LinkNotWritable", _CODE_ONLY))

        with it("should be refused in a batch by the same check"):
            expect(json.dumps(self.batched)).to(contain(_CODE_ONLY))

        with it("should leave the UX map as it was"):
            expect(self.project.text_of(_UX_FILE)).to(equal(self.before))
