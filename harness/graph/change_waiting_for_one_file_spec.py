"""A change that waits in the Change Log for one file of a format, and the edits made after it: it holds back only the
later changes of that file, and each change written meanwhile is written once (card 5ae6eb761302, issue 243: one change
kept every later card edit of the repository waiting)."""

import json
from dataclasses import replace

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import NodeChange
from harness.graph.persistent_node import CALLS_BEING_ANSWERED
from harness.graph.write_failures import EditWaitsInChangeLog
from harness.mcp.mcp_server import ProjectToolsets
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.throwaway_project import SERVED_SESSIONS, ThrowawayProject

CART_CARD, CART_CODE = "cart/.context/cart-model.md", "cart/cart.py"
TILL_CARD, TILL_CODE = "till/.context/till-model.md", "till/till.py"
CART, VOUCHER, TILL = "cart/cart", "cart/voucher", "till/till"
_CARD = "# {module}\n\n## {name}\n\nOne {module} of the shop.\n\n------\n----\n+ show(): str\n"
_CODE = "class {name}:\n    def show(self) -> str:\n        return ''\n"
FILES = {
    "cart/.context/module-context.md": "# cart\n",
    "till/.context/module-context.md": "# till\n",
    CART_CARD: _CARD.format(module="cart", name="Cart") + "\n## Voucher\n\nA voucher of the shop.\n\n------\n----\n+ show(): str\n",
    TILL_CARD: _CARD.format(module="till", name="Till"),
    CART_CODE: _CODE.format(name="Cart"),
    TILL_CODE: _CODE.format(name="Till"),
}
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

    def synched(self) -> None:
        """graph.synch called as the cdd server calls it, while the call is being answered."""
        with CALLS_BEING_ANSWERED.answering(ToolCall({}, self.root)):
            self.call("graph.synch")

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


def _waiting_for_cart_card() -> ShopOfTwoModules:
    """The shop with a member of Cart waiting for the markdown, a person having renamed its card by hand."""
    shop = ShopOfTwoModules()
    shop.new_member(CART_CODE, CART, "open(): bool")
    shop.by_hand(CART_CARD, "## Cart", "## Basket")
    shop.new_member(CART_CODE, CART, "total(): int")
    return shop


def _times_written(shop: ShopOfTwoModules, *files: str) -> list[int]:
    """How many times each of files writes the member total."""
    return [shop.text(file).count("total(") for file in files]


with description("a change waiting for one model document, changed by hand"):
    with before.all:
        self.shop = _waiting_for_cart_card()

    with after.all:
        self.shop.removed()

    with context("then a class of another document given a member, named by its card"):
        with before.all:
            self.shop.new_member(TILL_CARD, TILL, "total(): int")
            self.written, self.waiting, self.told = _times_written(self.shop, TILL_CARD, TILL_CODE), self.shop.waiting("markdown"), self.shop.failure_told("markdown")

        with it("should write it on the other document and in its code, once each"):
            expect(self.written).to(equal([1, 1]))

        with it("should leave only the first change waiting"):
            expect(self.waiting).to(equal([CART]))

        with it("should still tell why the first change waits"):
            expect(self.told).to(contain("changed by hand"))

    with context("then that class given another member, named by its code"):
        with before.all:
            self.shop.new_member(TILL_CODE, TILL, "closed(): bool")

        with it("should write it in the code and on the other document, once each"):
            expect([self.shop.text(file).count("closed(") for file in (TILL_CARD, TILL_CODE)]).to(equal([1, 1]))

    with context("then the cdd server started again"):
        with before.all:
            self.shop.server_started_again()
            self.written, self.waiting = _times_written(self.shop, TILL_CARD, TILL_CODE), self.shop.waiting("markdown")

        with it("should write the other document's change no second time"):
            expect(self.written).to(equal([1, 1]))

        with it("should still leave only the first change waiting"):
            expect(self.waiting).to(equal([CART]))

    with context("then the person put the card back, and graph.synch called"):
        with before.all:
            self.shop.by_hand(CART_CARD, "## Basket", "## Cart")
            self.shop.synched()

        with it("should hold each member once on its card and in its code"):
            expect(_times_written(self.shop, CART_CARD, CART_CODE, TILL_CARD, TILL_CODE)).to(equal([1, 1, 1, 1]))

        with it("should leave nothing waiting, and no failure told"):
            expect((self.shop.waiting("markdown"), self.shop.failure_told("markdown"))).to(equal(([], "")))


with description("a change waiting for a model document, then another class of that document given a member"):
    with before.all:
        self.shop = _waiting_for_cart_card()
        try:
            self.shop.new_member(CART_CARD, VOUCHER, "total(): int")
            self.refused = ""
        except EditWaitsInChangeLog as refused:
            self.refused = str(refused)

    with after.all:
        self.shop.removed()

    with it("should have it wait behind the first, and say so"):
        expect(self.refused).to(contain("has not written an earlier change"))

    with context("then the person put the card back, and graph.synch called"):
        with before.all:
            self.shop.by_hand(CART_CARD, "## Basket", "## Cart")
            self.shop.synched()

        with it("should write both changes once, in the order made, with nothing left waiting"):
            expect((_times_written(self.shop, CART_CARD), self.shop.waiting("markdown"))).to(equal(([2], [])))


# The lead, 2026-12-15: three additions waited while a robot wrote their bodies in the code by hand, and one member of
# ClassMove was logged three times.
_TILL_BY_HAND = _CODE.format(name="Till").rstrip("\n") + "\n\n    def open(self) -> bool:\n        raise NotImplementedError\n\n    def total(self) -> int:\n        # Written by hand.\n        return 3 + 4\n"
_CARD_CLASS = "cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model.MarkdownOoadClass"
_CODE_CLASS = "cdd_guidance.practices.clean_engineering.model.python.python_class_model.PythonClass"


def _with_body_by_hand(kind: str, file: str, server_started_again: bool, call_answered: bool = True) -> ShopOfTwoModules:
    """The shop after graph.synch wrote the member total of Till, which the log held three times, added by the class of
    kind in file and written in no format, while the code held its body, written by hand: graph.synch called while its call is answered, or by a script."""
    shop = ShopOfTwoModules()
    # An edit first, so the graph keeps the text of the code, which the body written by hand then changes.
    shop.new_member(TILL_CODE, TILL, "open(): bool")
    for _ in range(3):
        shop.graph.changes.append(NodeChange(kind, TILL, file, "new_member", {"declaration": "total(): int"}, node_name="Till", practice="clean_engineering"))
    (shop.root / TILL_CODE).write_text(_TILL_BY_HAND, encoding="utf-8")
    if server_started_again:
        shop.server_started_again()
    if call_answered:
        shop.synched()
    else:
        shop.call("graph.synch")
    return shop


with description("a member waiting in the log three times, whose body a person wrote in the code meanwhile"):
    with context("named by the class's card, then graph.synch called"):
        with before.all:
            self.shop = _with_body_by_hand(_CARD_CLASS, TILL_CARD, server_started_again=False)

        with after.all:
            self.shop.removed()

        with it("should leave the code as it was written by hand, the member in it once"):
            expect(self.shop.text(TILL_CODE)).to(equal(_TILL_BY_HAND))

        with it("should hold the member once on the card"):
            expect(_times_written(self.shop, TILL_CARD)).to(equal([1]))

        with it("should leave nothing waiting, and no failure told"):
            expect([(self.shop.waiting(format), self.shop.failure_told(format)) for format in ("markdown", "python")]).to(equal([([], ""), ([], "")]))

    with context("named by the class's card, then the cdd server started again and graph.synch called"):
        with before.all:
            self.shop = _with_body_by_hand(_CARD_CLASS, TILL_CARD, server_started_again=True)

        with after.all:
            self.shop.removed()

        with it("should leave the code as it was written by hand, the member in it once"):
            expect(self.shop.text(TILL_CODE)).to(equal(_TILL_BY_HAND))

        with it("should hold the member once on the card"):
            expect(_times_written(self.shop, TILL_CARD)).to(equal([1]))

        with it("should leave nothing waiting, and no failure told"):
            expect([(self.shop.waiting(format), self.shop.failure_told(format)) for format in ("markdown", "python")]).to(equal([([], ""), ([], "")]))

    with context("named by the class's code, then graph.synch called"):
        with before.all:
            self.shop = _with_body_by_hand(_CODE_CLASS, TILL_CODE, server_started_again=False)

        with after.all:
            self.shop.removed()

        with it("should leave the code as it was written by hand, the member in it once"):
            expect(self.shop.text(TILL_CODE)).to(equal(_TILL_BY_HAND))

        with it("should hold the member once on the card"):
            expect(_times_written(self.shop, TILL_CARD)).to(equal([1]))

        with it("should leave nothing waiting, and no failure told"):
            expect([(self.shop.waiting(format), self.shop.failure_told(format)) for format in ("markdown", "python")]).to(equal([([], ""), ([], "")]))

    with context("named by the class's code, then the cdd server started again and graph.synch called"):
        with before.all:
            self.shop = _with_body_by_hand(_CODE_CLASS, TILL_CODE, server_started_again=True)

        with after.all:
            self.shop.removed()

        with it("should leave the code as it was written by hand, the member in it once"):
            expect(self.shop.text(TILL_CODE)).to(equal(_TILL_BY_HAND))

        with it("should hold the member once on the card"):
            expect(_times_written(self.shop, TILL_CARD)).to(equal([1]))

        with it("should leave nothing waiting, and no failure told"):
            expect([(self.shop.waiting(format), self.shop.failure_told(format)) for format in ("markdown", "python")]).to(equal([([], ""), ([], "")]))


# Found by the Session robot, 2026-12-15: a synch a script called ended with the change still listed as waiting for the
# code, which held it.
with description("graph.synch called outside any call being answered, as a script calls it"):
    with before.all:
        self.shop = _with_body_by_hand(_CARD_CLASS, TILL_CARD, server_started_again=False, call_answered=False)

    with after.all:
        self.shop.removed()

    with it("should leave the code as it was written by hand, the member in it once"):
        expect(self.shop.text(TILL_CODE)).to(equal(_TILL_BY_HAND))

    with it("should leave nothing waiting, and no failure told"):
        expect([(self.shop.waiting(format), self.shop.failure_told(format)) for format in ("markdown", "python")]).to(equal([([], ""), ([], "")]))
