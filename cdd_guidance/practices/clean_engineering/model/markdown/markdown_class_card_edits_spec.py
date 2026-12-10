"""A class card rendered again by the markdown format's adapter for one edit of its class, as a node edit writes it
over the card's own lines: the card read into the one class it writes, the edit made on that class, and the card
rendered before and after it (card 7a20d7f40e7c)."""

from expects import contain, equal, expect, raise_error
from mamba import description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import NoMemberWritten
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass

CARD = [
    "## ChangeLog <<Repository>>",
    "",
    "The session's record of every edit.",
    "",
    "------",
    "+ position: int",
    "----",
    "+ append(change: NodeChange): NodeChange",
]


def _edited(operation: str, **arguments: object) -> tuple[list[str], list[str]]:
    """The card as the markdown adapter renders it before operation's edit of its class and after it."""
    card = MarkdownOoadClass("ChangeLog", 1)
    read = card.span_read(CARD, MarkdownCleanEngineeringModel)
    before = card.span_render(read)
    card.span_edited(read, operation, arguments)
    return before, card.span_render(read)


def _changed(before: list[str], after: list[str]) -> list[str]:
    return [line for line in after if line not in before]


with description("a class card rendered again for one edit of its class"):
    with description("that renames the class"):
        with it("should write the new name on the card's heading, with its marks"):
            expect(_changed(*_edited("rename", name="ChangeJournal"))).to(equal(["## ChangeJournal <<Repository>>"]))

    with description("that adds a property"):
        with it("should write the property among the card's properties"):
            _before, after = _edited("new_member", declaration="kept: bool")
            expect(after[after.index("------"):after.index("----")]).to(contain("+ kept: bool"))

    with description("that adds an operation"):
        with it("should write the operation among the card's operations"):
            _before, after = _edited("new_member", declaration="undo(): None")
            expect(after[after.index("----"):]).to(contain("+ undo(): None"))

    with description("that takes off a member, named by the name it had before the edit"):
        with it("should write the card without the member"):
            _before, after = _edited("remove_member", member="change-log/append", named_before={"member": "append"})
            expect(after).not_to(contain("+ append(change: NodeChange): NodeChange"))

    with description("that renames a member, named by the name it had before the edit"):
        with it("should write the member's new name on its line"):
            expect(_changed(*_edited("rename_member", member="last-position", name="first_position", named_before={"member": "position"}))).to(equal(["+ first_position: int"]))

    with description("that names a member the card does not write"):
        with it("should refuse it"):
            expect(lambda: _edited("remove_member", member="change-log/undo", named_before={"member": "undo"})).to(raise_error(MemberNotOnClass))

    with description("that adds a declaration writing no member"):
        with it("should refuse it"):
            expect(lambda: _edited("new_member", declaration="??")).to(raise_error(NoMemberWritten))


with description("a class's own span in a class model document"):
    with description("that is a plain section of the document"):
        with it("should be read as no card of the class"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(["## Constraint", "", "Write each change once."], MarkdownCleanEngineeringModel)).to(equal(None))

    with description("that is another class's card"):
        with it("should be read as no card of the class"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(["## NodeChange <<Value Object>>", "", "------", "+ path: str", "----"], MarkdownCleanEngineeringModel)).to(equal(None))

    with description("that is its card"):
        with it("should be read as the class its card writes"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(CARD, MarkdownCleanEngineeringModel).name).to(equal("ChangeLog"))
