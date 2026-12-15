"""Specs for where a step's code names what it invokes or observes: the line an edge from the step keeps, so a view
opens it under the line that names it (release-1-2-fixes report, section 7, item 13; scenario Follow Story Steps To
Code)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.step_lines import StepFile

# A Python story test: its Given on line 3 calls its seed ticket_on_board on line 6, below a comment naming it; its When on
# line 8 calls delete on line 10; its Then on line 12, whose words name delete, observes CHECKOUT_TICKET on line 14.
PYTHON_STORY = "\n".join(
    [
        '"""Delete Ticket: delete takes a ticket off the board."""',
        "",
        '@s.given("a ticket on the board")',
        "def _(world):",
        "    # ticket_on_board seeds it",
        "    world.ticket = ticket_on_board(world)",
        "",
        '@s.when("the Person deletes it")',
        "def _(world):",
        "    world.ticket.delete(world.board)",
        "",
        '@s.then("delete leaves no ticket")',
        "def _(world):",
        "    assert ticket_left(world) == CHECKOUT_TICKET",
    ]
)
PYTHON_STEPS = [3, 8, 12]

# A TypeScript story test: its When on line 1 calls delete on line 3, below a comment naming it.
TYPESCRIPT_STORY = "\n".join(["when('the Person deletes it', () => {", "  // delete takes it off the board", "  ticket.delete(board)", "})"])

# A scenarios file: its When on line 1, whose realization calls Ticket.delete on line 3.
MARKDOWN_STEPS = "\n".join(["*When* the Person deletes it", "", "    Ticket.delete(board)", "", "*Then* no ticket is left"])

# A scenarios file: its Given on line 1 links the example Grand Atlas by its path under other words, and its
# realization's comment on line 3 writes the example's name.
MARKDOWN_LINKED_STEP = "\n".join(["*Given* the Shop sells [the atlas](#sell-books/stock-books/stock-book/grand-atlas)", "", "    // Grand Atlas has no stock"])


with description("the lines a story test's steps are written on") as self:
    with context("in Python"):
        with before.each:
            self.file = StepFile(PYTHON_STORY, ".py", PYTHON_STEPS)

        with it("should find what the Given calls on the line that calls it, not on the comment above"):
            expect(self.file.line_naming(3, "ticket_on_board")).to(equal(6))

        with it("should find what the When calls on the line that calls it"):
            expect(self.file.line_naming(8, "delete")).to(equal(10))

        with it("should find what the Then observes on the line that compares it"):
            expect(self.file.line_naming(12, "CHECKOUT_TICKET")).to(equal(14))

        with it("should keep a name only the step's words hold on the step's own line"):
            expect(self.file.line_naming(12, "delete")).to(equal(12))

        with it("should keep a name only a later step calls on the step's own line"):
            expect(self.file.line_naming(3, "delete")).to(equal(3))

    with context("in TypeScript"):
        with it("should find what the step calls on the line that calls it, not on the comment above"):
            expect(StepFile(TYPESCRIPT_STORY, ".ts", [1]).line_naming(1, "delete")).to(equal(3))

    with context("in a scenarios file"):
        with it("should find what the step's realization calls on the line that calls it"):
            expect(StepFile(MARKDOWN_STEPS, ".md", [1, 5]).line_naming(1, "delete")).to(equal(3))

        with it("should find the example the step links on the line that links its path, not on a line writing its name"):
            expect(StepFile(MARKDOWN_LINKED_STEP, ".md", [1]).line_linking(1, "sell-books/stock-books/stock-book/grand-atlas")).to(equal(1))


with description("the code words of a step's body, read again at each refresh of the graph"):
    with before.each:
        from cdd_guidance.practices.stories.model import step_lines

        self.step_lines = step_lines
        step_lines.blanked.cache_clear()
        self.body = "cart.add(paid_order)  # the paid order\n"
        self.first = step_lines.code_words(self.body, ".py")
        self.again = step_lines.code_words(self.body, ".py")

    with it("should read the identifiers of its code, never the words of its comment"):
        expect(sorted(self.first)).to(equal(["add", "cart", "paid_order"]))

    with it("should blank the comments and strings of the same body once"):
        expect(self.step_lines.blanked.cache_info().misses).to(equal(1))


# Card 2f5349326f11: every refresh links each step of the Stories graph again, and finding where each step ends looked
# through every step of its file, so a file of many steps took time that grew with the square of its steps.
with description("the lines of a story test of many steps"):
    with before.all:
        import gc
        import time

        def took(count: int) -> float:
            text = "\n".join(f"@s.when('step {each}')\ndef _(world):\n    world.cart.add({each})\n" for each in range(count))
            starts = [1 + 4 * each for each in range(count)]
            file = StepFile(text, ".py", starts)
            gc.disable()
            try:
                start = time.perf_counter()
                for line in starts:
                    file.line_naming(line, "add")
                return time.perf_counter() - start
            finally:
                gc.enable()

        self.ratio = min(took(4_000) for _ in range(3)) / min(took(1_000) for _ in range(3))

    with it("should find each step's line in about four times the time for four times the steps"):
        from expects import be_below

        expect(self.ratio).to(be_below(8))
