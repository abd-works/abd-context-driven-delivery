"""A rename of a member whose class writes the same words twice, `_check_in` and `check_in`, which share one path since a
path drops the leading underscore: never made onto the name another member holds, nor of whichever member the path
happens to reach first (issue 306, card 0844e2afe484). Changes 5690 and 5691 renamed `_check_in` onto `check_in` and
`_message` onto `message`, so `Chat.check_in` called itself and every chat's check-in waited forever."""

from typing import Any

from expects import be_a, contain, equal, expect

from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotRenamable, MemberPathShared, OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import ShopOnGraph

_CHAT = """class Chat:
    def check_in(self, busy: bool) -> list:
        return self._check_in(busy)

    def _check_in(self, busy: bool) -> list:
        return [busy]
"""
_USE = """from work.chat import Chat


def used(chat: Chat) -> list:
    return chat.check_in(True)
"""
_CARD = "# work\n\n## Chat\n\n------\n----\n+ check_in(busy: bool): list\n- _check_in(busy: bool): list\n"
_MODEL = "work/.context/work-model.md"
_FILES = ("work/chat.py", "work/use.py", _MODEL)
_AS_THEY_WERE = {"work/chat.py": _CHAT, "work/use.py": _USE, _MODEL: _CARD}


def _shop() -> ShopOnGraph:
    return ShopOnGraph(dict(_AS_THEY_WERE))


def _texts(shop: ShopOnGraph) -> dict[str, str]:
    return {each: shop.text_of(each) for each in _FILES}


def _renamed(file: str, member: str, name: str) -> tuple[dict[str, str], Any]:
    """The texts of the example's files once Chat's member at member is renamed name by file, and the answer, or the
    failure the rename is refused with."""
    shop = _shop()
    try:
        try:
            answer = shop.edited(OoadClass, "work/chat", file, "rename_member", {"member": member, "name": name})
        except (MemberPathShared, MemberNotRenamable) as refused:
            answer = refused
        return _texts(shop), answer
    finally:
        shop.removed()


def _written_from_hand_edit(file: str, format: str) -> tuple[dict[str, str], Any]:
    """The texts of the example's files once the change a hand edit of the code logged, as change 5690 was, renaming
    `_check_in` to `check_in` at the path both share, is written in format, the class named by file, and whether it was
    written, or the failure it is refused with."""
    shop = _shop()
    try:
        node = OoadClass.from_graph_node(shop.node("work/chat"), shop.practice, file)
        change = node.change("rename_member", {"member": "work/chat/check-in", "name": "check_in"})
        change.named_before.update({"member": "_check_in"})
        try:
            answer = node.incorporate(format, change)
        except MemberNotRenamable as refused:
            answer = refused
        return _texts(shop), answer
    finally:
        shop.removed()


with description("a member of a class that writes the same words as a private member and a public one"):
    with context("renamed by the path both share"):
        with before.all:
            self.texts, self.refused = _renamed("work/chat.py", "work/chat/check-in", "arrive")

        with it("should be refused, naming both members"):
            expect((type(self.refused), self.refused.members)).to(equal((MemberPathShared, ["check_in", "_check_in"])))

        with it("should say how to name each of them"):
            expect(str(self.refused)).to(contain("work/chat/check_in", "work/chat/_check_in"))

        with it("should leave every file as it was"):
            expect(self.texts).to(equal(_AS_THEY_WERE))

    with context("renamed by the path both share on the class's card"):
        with before.all:
            self.texts, self.refused = _renamed(_MODEL, "work/chat/check-in", "arrive")

        with it("should be refused, naming both members"):
            expect(self.refused).to(be_a(MemberPathShared))

        with it("should leave every file as it was"):
            expect(self.texts).to(equal(_AS_THEY_WERE))

    with context("the private one renamed to the public one's name"):
        with before.all:
            self.texts, self.refused = _renamed("work/chat.py", "work/chat/_check_in", "check_in")

        with it("should be refused, naming the member it clashes with"):
            expect((type(self.refused), self.refused.clashing, str(self.refused))).to(equal((MemberNotRenamable, "check_in", self.refused.args[0])))

        with it("should name where the class declares it"):
            expect(str(self.refused)).to(contain("it already holds check_in, at work/chat.py:2"))

        with it("should leave every file as it was"):
            expect(self.texts).to(equal(_AS_THEY_WERE))

    with context("the public one renamed to its own name, which the private one's path is"):
        with before.all:
            self.texts, self.refused = _renamed("work/chat.py", "work/chat/check_in", "check_in")

        with it("should be refused, naming the private member, not the public one"):
            expect(str(self.refused)).to(contain("it already holds _check_in, at work/chat.py:5"))

    with context("the private one renamed to a name of its own"):
        with before.all:
            self.texts, self.answer = _renamed("work/chat.py", "work/chat/_check_in", "_arrive")

        with it("should rename the private member and its caller, and leave the public one"):
            expect(self.texts["work/chat.py"]).to(equal(_CHAT.replace("_check_in", "_arrive")))

    with context("written in the code from the change a hand edit logged, renaming the private one onto the public one"):
        with before.all:
            self.texts, self.refused = _written_from_hand_edit(_MODEL, "python")

        with it("should be refused, naming the member it clashes with"):
            expect((type(self.refused), self.refused.clashing)).to(equal((MemberNotRenamable, "check_in")))

        with it("should leave every file as it was, so the public one never calls itself"):
            expect(self.texts).to(equal(_AS_THEY_WERE))

    with context("written on the card from the change a hand edit logged, renaming the private one onto the public one"):
        with before.all:
            self.texts, self.refused = _written_from_hand_edit("work/chat.py", "markdown")

        with it("should be refused, naming the member it clashes with"):
            expect((type(self.refused), self.refused.clashing)).to(equal((MemberNotRenamable, "check_in")))

        with it("should leave every file as it was"):
            expect(self.texts).to(equal(_AS_THEY_WERE))
