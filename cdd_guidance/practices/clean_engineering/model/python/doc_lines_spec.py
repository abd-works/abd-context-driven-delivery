"""A doc comment a node tool writes in Python code, within the width of a line of code (card 3558b4728417)."""

from mamba import description, context, it
from expects import be_empty, equal, expect

from cdd_guidance.practices.clean_engineering.model.python.doc_lines import doc_comment_lines

_LONG = (
    "One edit graph.batch is sent: a node tool's published name, such as story.rename, and what that tool takes. "
    "Each object's generated client builds its own ({Object}Edits), so a page names no tool itself."
)


with description("a doc comment written in Python code"):
    with context("that fits on a line"):
        with it("should be one line between its quotes"):
            expect(doc_comment_lines("One edit to the model.", "    ")).to(equal(['    """One edit to the model."""']))

    with context("given on one line longer than a line of code"):
        with it("should be broken between words onto lines at its indent, none wider than 120 columns"):
            expect(doc_comment_lines(_LONG, "    ")).to(equal([
                '    """One edit graph.batch is sent: a node tool\'s published name, such as story.rename, and what that tool takes. Each',
                "    object's generated client builds its own ({Object}Edits), so a page names no tool itself.\"\"\"",
            ]))

        with it("should count the indent the lines are set at later"):
            expect([line for line in doc_comment_lines(_LONG, "    ", 120 - 8) if len(line) > 112]).to(be_empty)

    with context("of several lines"):
        with it("should keep each line and the blank line between them"):
            expect(doc_comment_lines("Module: graph\n\nThe change log.", "    ")).to(equal(['    """Module: graph', "", '    The change log."""']))
