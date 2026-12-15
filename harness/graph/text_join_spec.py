"""Two texts of a file worked out apart from one beginning, a person's and a tool's, joined line by line (card
8821c7a75dd6)."""

from expects import equal, expect
from mamba import context, description, it

from harness.graph.text_join import AddedTwice, JoinedText

_MAP = "# Map\n\n## Cart\n\n### Add Book\n\nAdds one book.\n\n### Pay\n"


def _joined(tools: str, files: str, beginning: str = _MAP) -> str | None:
    joined = JoinedText.of(beginning, tools, files)
    return joined.text if joined is not None else None


with description("the names a joined text has from the file alone"):
    with it("should be those the tool took away everywhere else, with their lines"):
        joined = JoinedText.of("from a import Job\n\nJob()\n\nx = 1\n", "from a import Task\n\nTask()\n\nx = 1\n", "from a import Job\n\nJob()\n\nx = Job(2)\ny = 3\n")
        expect(joined.names_left("from a import Job\n\nJob()\n\nx = 1\n", "from a import Task\n\nTask()\n\nx = 1\n")).to(equal({"Job": [5]}))


with description("a file a person and a tool changed from one beginning") as self:
    with context("on different lines"):
        with it("should hold both changes"):
            expect(_joined(_MAP.replace("### Pay", "### Pay Now"), _MAP.replace("one book.", "a gift."))).to(equal(_MAP.replace("### Pay", "### Pay Now").replace("one book.", "a gift.")))

        with it("should hold a line each side added at places of their own"):
            expect(_joined(_MAP + "\n### Leave\n", _MAP.replace("## Cart\n", "## Cart\n\nThe cart.\n"))).to(equal(_MAP.replace("## Cart\n", "## Cart\n\nThe cart.\n") + "\n### Leave\n"))

    with context("on lines beside each other"):
        with it("should be joined only where each line says a thing of its own, as a member in a class's box does"):
            members, reworded, added = "open()\nshow()\n", "opened()\nshow()\n", "open()\ntotal()\nshow()\n"
            expect([getattr(JoinedText.of(members, added, reworded, alone), "text", None) for alone in (False, True)]).to(equal([None, "opened()\ntotal()\nshow()\n"]))

    with context("on the same line"):
        with it("should not be joined, whatever words of it each changed"):
            expect(_joined(_MAP.replace("Add Book", "Add Novel"), _MAP.replace("Add Book", "Put Book"))).to(equal(None))
            expect(_joined(_MAP.replace("Adds one book.", "Adds one novel."), _MAP.replace("Adds one book.", "Puts one book."))).to(equal(None))

        with it("should be as the file has it once the tool's words are in it too"):
            expect(_joined(_MAP.replace("Add Book", "Add Novel"), _MAP.replace("Add Book", "Put Novel"))).to(equal(_MAP.replace("Add Book", "Put Novel")))
            expect(_joined(_MAP + "\n### Leave\n", _MAP + "\n### Leave\n\n### Return Book\n")).to(equal(_MAP + "\n### Leave\n\n### Return Book\n"))

        with it("should not be joined when the tool only moved the line's words"):
            expect(_joined(_MAP.replace("Add Book", "Book Add"), _MAP.replace("Add Book", "Add Book now"))).to(equal(None))

        with it("should be joined when both made the same change"):
            expect(_joined(_MAP.replace("Pay", "Buy"), _MAP.replace("Pay", "Buy"))).to(equal(_MAP.replace("Pay", "Buy")))

    with context("on lines with none between them"):
        with it("should not be joined"):
            expect(_joined("a\nB\nc\nd\n", "a\nb\nC\nd\n", "a\nb\nc\nd\n")).to(equal(None))

    with context("the tool having taken out what the person changed"):
        with it("should not be joined, also the other way round"):
            without = _MAP.replace("### Add Book\n\nAdds one book.\n\n", "")
            by_hand = _MAP.replace("one book.", "a gift.")
            expect((_joined(without, by_hand), _joined(by_hand, without))).to(equal((None, None)))

    with context("with lines both added at one place"):
        with it("should hold the person's, then the tool's, and say where"):
            joined = JoinedText.of(_MAP, _MAP + "\n### Leave\n", _MAP + "\n### Return Book\n\nBrings it back.\n")
            expect(joined.text).to(equal(_MAP + "\n### Return Book\n\nBrings it back.\n\n### Leave\n"))
            expect(joined.added_twice).to(equal((AddedTwice(11, 15, 17),)))

    with context("with line endings and a byte-order mark of its own"):
        with it("should be joined as if it had none"):
            expect(_joined(_MAP.replace("Pay", "Buy"), "﻿" + _MAP.replace("\n", "\r\n"))).to(equal(_MAP.replace("Pay", "Buy")))

    with context("that ends without a new line"):
        with it("should hold the lines both added at its end"):
            expect(_joined("a\nb\ntool", "a\nb\nfile", "a\nb")).to(equal("a\nb\nfile\ntool"))
