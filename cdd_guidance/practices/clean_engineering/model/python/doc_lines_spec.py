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

    # Card 09de17709a21: a line broken just before a list marker or a heading was read back as a list item or a heading.
    with context("whose words would break just before a list marker, a heading or a table"):
        with it("should start no continuation line with one"):
            started = []
            for marker in ("- each", "1. first", "# heading", "| cell", "Module: graph"):
                for filler in range(1, 16):
                    continued = [line.strip() for line in doc_comment_lines(f"{'word ' * 20}{'x' * filler} {marker} and more words after it", "    ")[1:]]
                    started += [line for line in continued if line.startswith(marker.split()[0])]
            expect(started).to(be_empty)

        with it("should keep every line within 120 columns"):
            said = f"{'word ' * 21}- each and more words after it"
            expect([line for line in doc_comment_lines(said, "    ") if len(line) > 120]).to(be_empty)

    with context("holding a line of example code set in from the margin, longer than a line of code"):
        with it("should keep that line whole, its indent and tabs as written"):
            code = "    graph.batch([" + ", ".join(f"edit_{each}" for each in range(30)) + "])"
            expect(doc_comment_lines(f"Use it so:\n{code}\n\tdone()", "    ")).to(equal(['    """Use it so:', f"    {code}", '    \tdone()"""']))
