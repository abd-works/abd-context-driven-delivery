"""The markup a scenarios file writes a step and an example on: the cells of a table line, a step's line said again
with its new words, its indent, line break and line ending kept, and an example's row written from its read alone."""

from expects import be_none, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.markdown.markup import ExampleRowLine, MarkdownExample, MarkdownStep, table_cells, table_line
from cdd_guidance.practices.stories.model.markdown.scenario_parts import ExamplesTable


def _step_read_from(line: str, keyword: str, text: str) -> MarkdownStep:
    """A step saying text, opening with keyword, read from line."""
    step = MarkdownStep(text)
    step.keyword = keyword
    step.read_from(line)
    return step


with description("a line of a markdown table"):
    with context("holding cells"):
        with it("should be its cells, each without the spaces around it"):
            expect(table_cells("  | scenario | friend |  ")).to(equal(["scenario", "friend"]))

    with context("holding a cell whose text has a pipe in it"):
        with it("should write the pipe escaped"):
            expect(table_line(["Tiny | Atlas", "20"])).to(equal("| Tiny \\| Atlas | 20 |"))

        with it("should read the cell back as it was given"):
            expect(table_cells(table_line(["Tiny | Atlas", "20"]))).to(equal(["Tiny | Atlas", "20"]))

    with context("that is no table line"):
        with it("should hold no cells"):
            expect(table_cells("*Given* a cart")).to(be_none)


def _row_read(*lines: str) -> dict:
    """The example the last of lines gives, read under an Examples heading after the lines before it."""
    table = ExamplesTable()
    table.heading("examples", 4, "Examples")
    for line in lines[:-1]:
        table.row(line)
    return table.row(lines[-1])


with description("a cell of an outline's Examples table"):
    with context("written as one name of the code in backticks"):
        with it("should read as the name without its backticks"):
            expect(_row_read("| change | code |", "| --- | --- |", "| an import | `from typing import TypedDict` |")["code"]).to(equal("from typing import TypedDict"))

    # Write Node Edit To Code, the outline of a Python class edit writing its imports, rows 1 and 4 (card 23c02f1e52b6).
    with context("starting and ending with two names of the code, each in its own backticks"):
        with it("should read as written, each name keeping its backticks"):
            cell = "`from typing import TypedDict` after its doc comment, and `class ChangeLog(TypedDict):`"
            expect(_row_read("| change | code |", "| --- | --- |", f"| an import | {cell} |")["code"]).to(equal(cell))


with description("a step read from its line, saying something new"):
    with context("on a line indented under the step it continues, ending in a line break"):
        with it("should be the line with its new words, its indent, line break and line ending kept"):
            step = _step_read_from("  *And* the order holds a book  \n", "And", "the order holds a book")
            step.text = "the order holds two books"
            expect(step.line_said_again()).to(equal("  *And* the order holds two books  \n"))

    with context("on a line ending in no line break"):
        with it("should be the line with its new words and no line break"):
            step = _step_read_from("*Then* the order is wrapped\r\n", "Then", "the order is wrapped")
            step.text = "the order is boxed"
            expect(step.line_said_again()).to(equal("*Then* the order is boxed\r\n"))

    with context("read from no line"):
        with it("should say no line"):
            expect(MarkdownStep("the order is wrapped").line_said_again()).to(be_none)


with description("an example read from its row, outside any scenario"):
    with context("with a field written"):
        with it("should be its row with only that cell written anew"):
            example = MarkdownExample("to a sister", {"scenario": "to a sister", "friend": "Ann"}, ExampleRowLine("| to a sister |  Ann |\n", ["scenario", "friend"]))
            example.value = {"scenario": "to a sister", "friend": "Anna"}
            expect(example.row_line()).to(equal("| to a sister | Anna |\n"))

    with context("unchanged"):
        with it("should be its row as read"):
            example = MarkdownExample("to a sister", {"scenario": "to a sister", "friend": "Ann"}, ExampleRowLine("| to a sister |  Ann |\n", ["scenario", "friend"]))
            expect(example.row_line()).to(equal("| to a sister |  Ann |\n"))
