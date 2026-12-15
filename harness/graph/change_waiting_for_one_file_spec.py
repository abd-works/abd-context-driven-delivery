"""A change that waits in the Change Log for one file of a format, and the edits made after it: it holds back only the
later changes of that file, and each change written meanwhile is written once (card 5ae6eb761302, issue 243: one change
kept every later card edit of the repository waiting)."""

import errno
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.change_log import NodeChange
from harness.graph.persistent_node import PersistentNode
from harness.graph.two_module_shop_spec_support import CART, CART_CARD, CART_CODE, CODE, TILL, TILL_CARD, TILL_CODE, VOUCHER, ShopOfTwoModules
from harness.graph.write_failures import EditWaitsInChangeLog


def _waiting_for_cart_card() -> ShopOfTwoModules:
    """The shop with a member of Cart waiting for the markdown, whose write of its card failed."""
    shop = ShopOfTwoModules()
    shop.new_member(CART_CODE, CART, "open(): bool")
    with patch.object(PersistentNode, "_lines_written_where_held", _markdown_failing(PersistentNode._lines_written_where_held)):
        shop.new_member(CART_CODE, CART, "total(): int")
    return shop


def _markdown_failing(written: object) -> object:
    """written, failing for each write of a change in markdown."""
    def failing(node: PersistentNode, format: str, change: object) -> bool:
        if format == "markdown":
            raise OSError(errno.ENOSPC, "No space left on device")
        return written(node, format, change)

    return failing


def _times_written(shop: ShopOfTwoModules, *files: str) -> list[int]:
    """How many times each of files writes the member total."""
    return [shop.text(file).count("total(") for file in files]


with description("a change waiting for one model document, whose write failed"):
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
            expect(self.told).to(contain("No space left on device"))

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

        with it("should write the change that waited, its card now one that can be written"):
            expect((self.waiting, _times_written(self.shop, CART_CARD, CART_CODE))).to(equal(([], [1, 1])))

    with context("then graph.synch called, once the card can be written"):
        with before.all:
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

    with context("then graph.synch called, once the card can be written"):
        with before.all:
            self.shop.synched()

        with it("should write both changes once, in the order made, with nothing left waiting"):
            expect((_times_written(self.shop, CART_CARD), self.shop.waiting("markdown"))).to(equal(([2], [])))


# The lead, 2026-12-15: three additions waited while a robot wrote their bodies in the code by hand, and one member of
# ClassMove was logged three times.
_TILL_BY_HAND = CODE.format(name="Till").rstrip("\n") + "\n\n    def open(self) -> bool:\n        raise NotImplementedError\n\n    def total(self) -> int:\n        # Written by hand.\n        return 3 + 4\n"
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
