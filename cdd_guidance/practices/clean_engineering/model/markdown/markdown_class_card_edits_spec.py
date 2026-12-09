"""A class card rendered again by the markdown format's adapter for one edit of its class, as a node edit writes it
over the card's own lines: the card read into the one class it writes, the edit made on that class, and the card
rendered before and after it (card 7a20d7f40e7c)."""

from expects import contain, equal, expect, raise_error
from mamba import description, it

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


def _edited(operation: str, **arguments: str) -> tuple[list[str], list[str]]:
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

    with description("that adds a declaration writing no member"):
        with it("should refuse it"):
            expect(lambda: _edited("new_member", declaration="??")).to(raise_error(NoMemberWritten))
