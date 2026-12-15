"""A change of the Change Log on a class a format holds no place for, which leaves nothing waiting, and one on a class
whose place a person's hand edit took out of the file, which is told and waits (card 5ae6eb761302: a member added to ListedChoices, a class no model markdown has a card of, kept every later card edit
of the repository waiting)."""

import json

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.mcp.mcp_server import ProjectToolsets
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.throwaway_project import SERVED_SESSIONS, ThrowawayProject

CART_CARD, CART_CODE = "cart/.context/cart-model.md", "cart/cart.py"
TILL_CARD, TILL_CODE = "till/.context/till-model.md", "till/till.py"
CART, GIFT, TILL = "cart/cart", "cart/gift", "till/till"
_CARD = "# {module}\n\n## {name}\n\nOne {module} of the shop.\n\n------\n----\n+ show(): str\n"
_CODE = "class {name}:\n    def show(self) -> str:\n        return ''\n"
FILES = {
    "cart/.context/module-context.md": "# cart\n",
    "till/.context/module-context.md": "# till\n",
    CART_CARD: _CARD.format(module="cart", name="Cart") + "\n## Voucher\n\nA voucher of the shop.\n\n------\n----\n+ show(): str\n",
    TILL_CARD: _CARD.format(module="till", name="Till"),
    # No card of the model markdown declares Gift.
    CART_CODE: _CODE.format(name="Cart") + "\n\n" + _CODE.format(name="Gift"),
    TILL_CODE: _CODE.format(name="Till"),
}
EDITS_OF_GIFT = (
    ("new_class_after", {"name": "Wrapping", "description": "A wrapping."}),
    ("new_member", {"declaration": "wrapped(): bool"}),
    ("edit_member", {"member": f"{GIFT}/show", "declaration": "show(): bool"}),
    ("rename_member", {"member": f"{GIFT}/show", "name": "shown"}),
    ("remove_member", {"member": f"{GIFT}/shown"}),
    ("set_bases", {"bases": ["Cart"]}),
    ("edit_description", {"description": "A gift."}),
    ("rename", {"name": "Present"}),
)
# What the chat is told of a member its class's card, renamed by hand, does not hold the class for.
GONE = (
    f"{CART_CARD} was changed by hand and no longer holds Cart, which change 2 (new_member on {CART}) was made on, so markdown did not write it: "
    f"put Cart back in {CART_CARD} as it was, and the next synch writes the change"
)
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class ShopOfTwoModules:
    """A throwaway shop of two modules, each with its model markdown and its code, whose class tools write both."""

    def __init__(self) -> None:
        self._project = ThrowawayProject()
        self.root = self._project.root
        (self.root / ".git").mkdir()
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"model": {"formats": ["markdown", "python"]}}}}
        session = json.dumps({"name": "main", "workpath": str(self.root), "practices": practices})
        for file, text in {**FILES, ".sessions/main/session.json": session}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self._server_started()

    def _server_started(self) -> None:
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])
        ToolCall({}, self.root).session.session_graph.current_of("clean_engineering", [self.root / CART_CARD, self.root / TILL_CARD])

    def server_started_again(self) -> None:
        SERVED_SESSIONS.forget_under(self.root)
        self._server_started()

    def call(self, tool: str, **arguments):
        return self._server.invoke(tool, arguments)

    def new_member(self, file: str, path: str, declaration: str) -> None:
        self.call("ooad-class.new_member", file=file, read_path=path, declaration=declaration)

    def by_hand(self, file: str, old: str, new: str) -> None:
        (self.root / file).write_text(self.text(file).replace(old, new, 1), encoding="utf-8")

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    @property
    def graph(self):
        return ToolCall({}, self.root).session.session_graph.graph

    def waiting(self, format: str) -> list[str]:
        """The path of the class of each change still waiting for format."""
        changes = self.graph.changes
        return [change.node_path for each in self.graph.active_fidelity_formats if each.format == format for change in changes.waiting_for(each)]

    def failure_told(self, format: str) -> str:
        return self.graph.changes.failure_of(format)

    def removed(self) -> None:
        self._project.close()


with description("a class its code declares and no card of the model markdown"):
    with before.all:
        self.shop = ShopOfTwoModules()

    with after.all:
        self.shop.removed()

    with context("given each edit of a class in turn"):
        with before.all:
            self.told = {}
            for edit, arguments in EDITS_OF_GIFT:
                self.shop.call(f"ooad-class.{edit}", file=CART_CODE, read_path=GIFT, **arguments)
                if self.shop.waiting("markdown") or self.shop.failure_told("markdown"):
                    self.told[edit] = self.shop.failure_told("markdown")

        with it("should leave no edit waiting for the markdown, and tell no failure"):
            expect(self.told).to(equal({}))

        with it("should leave the markdown as it was"):
            expect(self.shop.text(CART_CARD)).to(equal(FILES[CART_CARD]))

        with context("then a class of the same code given a member, which its card takes"):
            with before.all:
                self.shop.new_member(CART_CODE, CART, "total(): int")

            with it("should write it on the card and in the code, once each"):
                expect([self.shop.text(file).count("total(") for file in (CART_CARD, CART_CODE)]).to(equal([1, 1]))


with description("a class given a member in its code once a person renamed its card by hand"):
    with before.all:
        self.shop = ShopOfTwoModules()
        self.shop.new_member(CART_CODE, CART, "open(): bool")
        self.shop.by_hand(CART_CARD, "## Cart", "## Basket")
        self.shop.new_member(CART_CODE, CART, "total(): int")
        self.told, self.waiting = self.shop.failure_told("markdown"), self.shop.waiting("markdown")

    with after.all:
        self.shop.removed()

    with it("should have the hand edit told to the chat, never passed over"):
        expect(self.told).to(contain("changed by hand"))

    with it("should have the change waiting for the markdown"):
        expect(self.waiting).to(equal([CART]))

    with context("the cdd server having started again"):
        with before.all:
            self.shop.server_started_again()
            self.told, self.waiting = self.shop.failure_told("markdown"), self.shop.waiting("markdown")

        with it("should have the change waiting still, told as the card gone from the document"):
            expect((self.told, self.waiting)).to(equal((GONE, [CART])))

    with context("the person having put the card back, and graph.synch called"):
        with before.all:
            self.shop.by_hand(CART_CARD, "## Basket", "## Cart")
            self.shop.call("graph.synch")

        with it("should write the member on the card once, with nothing left waiting"):
            expect((self.shop.text(CART_CARD).count("total("), self.shop.waiting("markdown"))).to(equal((1, [])))
