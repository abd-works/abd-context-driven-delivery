"""Where a markdown model document declares each member of a class card, which a member just put on a card is taken
into the knowledge graph at (card 09de76f6dbd1)."""

from expects import be_none, equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.reading.card_lines import CardLines

DOCUMENT = "\n".join([
    "# Change Log Persistence Model",
    "",
    "## ChangeLog",
    "",
    "The session's record of every edit.",
    "",
    "------",
    "+ last_position: int",
    "----",
    "+ append(change: NodeChange): NodeChange",
    "",
    "## NodeChange <<Value Object>>",
    "",
    "------",
    "+ position: int",
])

with description("the lines of a markdown model document"):
    with description("asked for a member its class's card declares"):
        with it("should answer the line of a property"):
            expect(CardLines(DOCUMENT).member_line("ChangeLog", "last_position")).to(equal(8))

        with it("should answer the line of an operation"):
            expect(CardLines(DOCUMENT).member_line("ChangeLog", "append")).to(equal(10))

        with it("should answer the line on the class's own card, not another card's member of that name"):
            expect(CardLines(DOCUMENT).member_line("NodeChange", "position")).to(equal(15))

    with description("asked for a member its class's card does not declare"):
        with it("should answer none"):
            expect(CardLines(DOCUMENT).member_line("NodeChange", "append")).to(be_none)

    with description("asked for a member of a class no card describes"):
        with it("should answer none"):
            expect(CardLines(DOCUMENT).member_line("FileTexts", "append")).to(be_none)
