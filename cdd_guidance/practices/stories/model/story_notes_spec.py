"""The list a story's notes hold under a heading of its own, such as its Evidence or its Domain terms, read and written
again in the form the notes hold it: a list, a table, or lines of text, with the words above it kept (card 9d08cfbe8d98:
an Evidence table read as no items was then replaced by a list, and the words above a Domain terms list were lost)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.story_notes import NotesListing

_TABLE = (
    "The dashboard opens first.\n"
    "\n"
    "### Evidence\n"
    "\n"
    "| Source | Note |\n"
    "|--------|------|\n"
    "| `story-map.md` | Story Map Dashboard |\n"
    "| `sketch.md` | node inspector |\n"
    "\n"
    "### Domain terms\n"
    "\n"
    "- ++story map++"
)

_TEXT = (
    "### Evidence\n"
    "\n"
    "Observed (`code_measures_spec.py`).\n"
    "\n"
    "### Domain terms\n"
    "\n"
    "Each term links to its class in the model.\n"
    "\n"
    "- ++ticket++ — a card on the board.\n"
    "- ++session++ — the ticket's folder of work."
)


with description("the list a story's notes hold under a heading"):
    with context("that is a table"):
        with before.each:
            self.listing = NotesListing(_TABLE, "Evidence")

        with it("should read each row of the table, its heading row aside"):
            expect(self.listing.items).to(equal(["`story-map.md` | Story Map Dashboard", "`sketch.md` | node inspector"]))

        with it("should write the items as rows of the same table, its heading row kept"):
            expect(self.listing.written(["`story-map.md` | Story Map Dashboard", "`thin-slice.md` | lanes"])).to(equal(_TABLE.replace("| `sketch.md` | node inspector |", "| `thin-slice.md` | lanes |")))

        with it("should write the notes as they were when given the items it read"):
            expect(self.listing.written(self.listing.items)).to(equal(_TABLE))

    with context("that is a table with no rows yet"):
        with it("should write the items as its rows, right under its heading row"):
            expect(NotesListing("### Evidence\n\n| Source | Note |\n|---|---|", "Evidence").written(["`sketch.md` | lanes"])).to(equal("### Evidence\n\n| Source | Note |\n|---|---|\n| `sketch.md` | lanes |"))

    with context("that is a line of text"):
        with before.each:
            self.listing = NotesListing(_TEXT, "Evidence")

        with it("should read the line"):
            expect(self.listing.items).to(equal(["Observed (`code_measures_spec.py`)."]))

        with it("should write the notes as they were when given the items it read"):
            expect(self.listing.written(self.listing.items)).to(equal(_TEXT))

    with context("that is a list under words of its own"):
        with before.each:
            self.listing = NotesListing(_TEXT, "Domain terms")

        with it("should read the items of the list alone"):
            expect(self.listing.items).to(equal(["++ticket++ — a card on the board.", "++session++ — the ticket's folder of work."]))

        with it("should keep the words above the list when the list changes"):
            expect(self.listing.written(["ticket"])).to(equal(_TEXT.replace("\n- ++session++ — the ticket's folder of work.", "")))

    with context("that a story has none of"):
        with it("should add it as a list under its heading, after the other notes"):
            expect(NotesListing("The dashboard opens first.", "Evidence").written(["Shop interview"])).to(equal("The dashboard opens first.\n\n### Evidence\n\n- Shop interview"))
