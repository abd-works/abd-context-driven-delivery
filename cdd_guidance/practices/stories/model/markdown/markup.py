"""How the markdown story formats mark up text and steps: names without their links, backticks, and emphasis, and a
step as the `*Given* a cart` line it is read from and written as."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, NamedTuple, Optional

from cdd_guidance.practices.stories.model.example_links import EXAMPLE_LINK
from cdd_guidance.practices.stories.model.markdown.links import unlink
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.story_map import Example, Step

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.location import Location
    from harness.graph.node_lines import NodeLines

_BOLD_TERM = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_VALUE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
# An underlined term written as a link, ++[cart](domain-model.md#cart-…)++: the label is the term the step names.
_LINKED_TERM = re.compile(r"\+\+\[([^\]\n]+)\]\([^)\n]*\)\+\+")
_STEP_CONTINUATION = re.compile(r"^(And|But)\s+", re.IGNORECASE)
TABLE_LINE = re.compile(r"^\s*\|(.+)\|\s*$")
# A cell's own pipe, as a markdown table writes one, and the pipe between two cells, which no backslash comes before.
_ESCAPED_PIPE = "\\|"
_CELL_BORDER = re.compile(r"(?<!\\)\|")
# A step line as markdown writes one: `*Given* a cart`.
STEP_LINE = re.compile(r"^\s*\*(Given|When|Then|And|But)\*\s")
# A step's line up to the first of its words: ``*Given* `` or ``- Given ``.
STEP_OPENED = re.compile(r"^\s*(?:\*(?:Given|When|Then|And|But)\*|[-*]\s+(?:Given|When|Then|And|But)\b)\s*", re.IGNORECASE)


def strip_backticks(text: str) -> str:
    """The text without the backticks wrapped around it, when they are one code span around the whole of it. Text that
    starts with one code span and ends with another, as "`import re` then `class A:`", is read as written, since its
    first and last backticks wrap two names, not the text (card 23c02f1e52b6)."""
    s = text.strip()
    while (inner := _one_code_span(s)) is not None:
        s = inner.strip()
    return s


def _one_code_span(text: str) -> Optional[str]:
    """What the code span text is wrapped in holds, when text is one span: the run of backticks it opens with closes it
    at its end and nowhere before, as markdown closes a span at the next run of as many backticks; none otherwise."""
    fence = text[: len(text) - len(text.lstrip("`"))]
    inner = text[len(fence): len(text) - len(fence)]
    if not fence or len(text) < 2 * len(fence) + 1 or not text.endswith(fence) or inner.endswith("`"):
        return None
    return None if re.search(rf"(?<!`){fence}(?!`)", inner) else inner


def strip_markup(text: str) -> str:
    """The text without its links, backticks, and the emphasis wrapped around it."""
    s = strip_backticks(unlink(text))
    while s.startswith("*") and s.endswith("*") and len(s) >= 2:
        s = strip_backticks(s[1:-1].strip())
    return strip_backticks(s)


_TERM_MARKS = re.compile(r"\*\*|\+\+|`")


def plain_words(text: str) -> str:
    """A step's words as a reader says them: its links, bold terms, underlined terms, italic values and backticks
    reduced to the words they mark, for a page that shows the step rather than the markdown it is written in."""
    return _ITALIC_VALUE.sub(r"\1", _TERM_MARKS.sub("", unlink(text)))


def words_in_code(text: str) -> str:
    """A step's words as a story test in code says them, plain: its links reduced to the words they mark, since a link
    leads nowhere from the story test's folder, and its bold and underlined terms, its actor among them, to their words,
    as the person asked on 2026-12-16 (card 1f24ac5d779b) and as story tests are written by hand; a name of the code stays
    in its backticks. A step's code is found by its place, so the words it says there need not carry the marks."""
    return unlink(text).replace("++", "").replace("**", "")


def table_cells(line: str) -> Optional[List[str]]:
    """The cells of a table line, each without the spaces around it and each ``\\|`` in it read as the ``|`` it
    escapes; none for a line that is no table line."""
    found = TABLE_LINE.match(line)
    return [cell.strip().replace(_ESCAPED_PIPE, "|") for cell in _CELL_BORDER.split(found.group(1))] if found else None


def table_line(cells: Iterable[Any]) -> str:
    """cells as a table line, each ``|`` in a cell written ``\\|``, as a markdown table escapes it, so the line reads
    back as the cells it was given (``table_cells``)."""
    return "| " + " | ".join(str(cell).replace("|", _ESCAPED_PIPE) for cell in cells) + " |"


class ExampleRowLine(NamedTuple):
    """The line an example row was read from, as written, the headers of the table it sits in, the links to a model's
    headings its group heading and header row write, by the heading's words, and the line's number in its file; 0 for a
    row no file holds yet."""

    line: str
    headers: List[str]
    links: Dict[str, List[str]] = {}
    number: int = 0

    def written(self, cells: Dict[str, str], read: Dict[str, str]) -> str:
        """The line with each cell whose value differs from read written as cells says it, every other cell, the
        indent and the line ending as read."""
        words = self.line.rstrip("\r\n")
        read_cells = table_cells(words) or []
        kept = [index < len(read_cells) and cells.get(header, "") == read.get(header, "") for index, header in enumerate(self.headers)]
        written = [read_cells[index] if kept[index] else cells.get(header, "") for index, header in enumerate(self.headers)]
        indent = words[: len(words) - len(words.lstrip())]
        ending = self.line[len(self.line.rstrip("\r\n")):]
        return f"{indent}{table_line(written)}{ending}"


class MarkdownExample(Example):
    """An example read from a row of a markdown examples table. It keeps the row's line and its table's headers, so an
    unchanged example is written back as read, an edited one changes only the cells the edit changed, and one taken off
    its scope writes no line. The links of the heading that names its table's class save with the graph
    (``heading_links``), so the example is linked to that class alone, and so do the paths of the examples its cells link
    (``example_links``), so it refers to each of them."""

    graph_facts = (*Example.graph_facts, "heading_links", "example_links")

    def __init__(self, name: str, fields: "Dict[str, str] | str", read: ExampleRowLine) -> None:
        super().__init__(name, fields)
        self.read = read
        self.read_row: Dict[str, str] = dict(self.row)

    @property
    def heading_links(self) -> Dict[str, List[str]]:
        """The links to a model's heading the heading that names its table's class writes, by the heading's words: its
        group heading, else its first column's header (*ExamplesTable.heading_links*)."""
        return self.read.links

    @property
    def read_at(self) -> int:
        return self.read.number

    @property
    def example_links(self) -> List[str]:
        """The path of each example a cell of its row links by name (``[from three subscriptions](#choose-lines/apply-family-discount/from-three-subscriptions)``),
        in the order its cells write them: the examples it refers to."""
        return [found.group("path") for found in EXAMPLE_LINK.finditer(self.line() or self.read.line)]

    @classmethod
    def named(cls, name: str) -> "MarkdownExample":
        """An example called name, read from no row yet, made to stand on the knowledge graph's node of it."""
        return cls(name, {}, ExampleRowLine("", []))

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "NodeLines":
        """Its table from the header row down to its own row (*ExampleTableLines*)."""
        # The example's lines import this module.
        from cdd_guidance.practices.stories.model.markdown.example_node_lines import ExampleTableLines

        return ExampleTableLines(self._graph_node, texts, place)

    def span_read(self, lines: List[str], adapter: type) -> "Optional[MarkdownExample]":
        """The example its span, lines, writes: its own row, the last, under the header row, the first; none when they
        are not a table."""
        headers, cells = (table_cells(lines[0]), table_cells(lines[-1])) if len(lines) >= 2 else (None, None)
        if headers is None or cells is None:
            return None
        fields = dict(zip(headers, cells))
        name = next((fields[column] for column in Example.naming_columns if fields.get(column)), "example")
        read = type(self)(name, fields, ExampleRowLine(lines[-1], headers))
        read.table_above = lines[:-1]
        return read

    def span_render(self, read: "MarkdownExample") -> List[str]:
        """Its table down to its row as read, the row as it says now (``row_line``)."""
        return [*read.table_above, read.row_line().rstrip("\r\n")]

    def span_edited(self, read: "MarkdownExample", operation: str, arguments: Dict[str, Any]) -> None:
        """Write each cell the edit gives (``row``, by column) as it gives it, in the column whose header says those
        words, however the header marks them up; every other cell stays as the file writes it, its backticks and links
        with it, which the words the graph holds of it do not say. A column the table does not have is refused."""
        columns = {strip_markup(column): column for column in read.value}
        if operation != "example_written" or not arguments["row"].keys() <= columns.keys():
            raise OwnLinesNotWritten(self, operation)
        read.value = {**read.value, **{columns[column]: text for column, text in arguments["row"].items()}}

    def line(self) -> str:
        """Its row as it stands now: the line it was read from while no cell under its headers changed, the line with the
        changed cells written anew otherwise, and nothing once it has left its scope."""
        return self.row_line() if self.parent is not None else ""

    def row_line(self) -> str:
        """Its row as it says now, from the row it was read from alone: that line while no cell under its headers
        changed, the line with the changed cells written anew otherwise."""
        row = self.row
        if all(row.get(header, "") == self.read_row.get(header, "") for header in self.read.headers):
            return self.read.line
        return self.read.written(row, self.read_row)

    def clone(self) -> "MarkdownExample":
        """A copy that still writes the row it was read from."""
        copied = type(self)(self.name, dict(self.value) if isinstance(self.value, dict) else self.value, self.read)
        copied.sequential_order, copied.scope, copied.read_row = self.sequential_order, self.scope, dict(self.read_row)
        return copied


class MarkdownStep(Step):
    """Step whose text may still carry a markdown And or But prefix."""

    markdown_line: Optional[tuple] = None
    """The keyword, text, and line the step was read with, so an unchanged step is written back as read; None for a
    step read from no line."""

    def read_from(self, line: str) -> None:
        """Keep line as the one this step was read from, with the keyword and text it says now, and take the concepts,
        values and actor its markup names: its bold terms are the concepts, the first its actor, and its italic values
        the values. The step's text keeps its words without their links, so the underlined terms the line links are
        kept as its linked terms."""
        self.markdown_line = (self.keyword, self.text, line)
        self.linked_terms = [term.strip() for term in _LINKED_TERM.findall(line)]
        actor = _BOLD_TERM.search(self.text)
        self.concepts = _BOLD_TERM.findall(self.text)
        self.values = [value.strip("`").strip() for value in _ITALIC_VALUE.findall(self.text) if value]
        self.actor = actor.group(1).strip() if actor else ""

    def _copy_fields(self, original: Step, copy_part) -> None:
        """Take original as every step copy does, and the line it was read from, which a markdown step's copy still
        writes, and whose links the story explorer opens as class cards."""
        super()._copy_fields(original, copy_part)
        if isinstance(original, MarkdownStep):
            self.markdown_line, self.text = original.markdown_line, original.text

    @property
    def written_text(self) -> str:
        """Its words with the links its line writes, while it says what it was read with, so a story test written from
        it links the same domain terms (``the Shop keeps [Order](domain-model.md#order-entity) paid order``); its text
        otherwise."""
        if self.markdown_line is None or self.markdown_line[:2] != (self.keyword, self.text):
            return self.text
        return STEP_OPENED.sub("", self.markdown_line[2]).strip()

    def say(self, keyword: str, text: str) -> None:
        """Have it say text after keyword, as an edit gives them: its line is written again when it writes links text does
        not, since the text it was read with keeps none of them and so is the same."""
        if self.markdown_line is not None and self.written_text != text:
            self.markdown_line = ("", "", self.markdown_line[2])
        self.keyword, self.text = keyword, text

    def line_as_read(self) -> Optional[str]:
        """The line this step was read from, while its keyword and text are unchanged; otherwise None."""
        if self.markdown_line is None or self.markdown_line[:2] != (self.keyword, self.text):
            return None
        return self.markdown_line[2]

    def line_said_again(self) -> Optional[str]:
        """The line this step was read from with what it says now written in it, the line's indent, its line break and
        its line ending kept; none for a step read from no line."""
        if self.markdown_line is None:
            return None
        read = self.markdown_line[2]
        words = read.rstrip("\r\n")
        indent = words[: len(words) - len(words.lstrip())]
        return indent + step_line(self) + (_LINE_BREAK if words.endswith(_LINE_BREAK) else "") + read[len(words):]

    def display_text(self) -> str:
        """Step text without a leading And or But. The keyword already says which."""
        return _STEP_CONTINUATION.sub("", self.text).strip()



def step_prose(step: Step) -> str:
    """A step's text as markdown writes it after its keyword: without a leading And or But on a markdown step."""
    return step.display_text() if isinstance(step, MarkdownStep) else step.text


def step_line(step: Step) -> str:
    """One step as markdown writes it: `*Given* a cart`."""
    return f"*{step.keyword}* {step_prose(step)}"


def step_lines(step: Step) -> List[str]:
    """A step and the steps chained onto it as markdown lines, with its realization fence when it has a call graph."""
    lines = [step_line(step)] + [step_line(extra) for extra in step.ands]
    if getattr(step, "call_graph", None):
        lines.extend(["", "```realization", step.call_graph.block(), "```"])
    return lines


# How the scenarios template ends a step line that another step line follows: two spaces, a markdown line break.
_LINE_BREAK = "  "
# How the scenarios template indents an And or But under the step it continues.
_CONTINUATION_INDENT = "  "


def step_block_lines(steps: List[Step]) -> List[str]:
    """Steps as the scenarios template writes them: each step, the And and But lines chained onto it indented under
    it, its realization fence after them, and every step line that another step line follows ending in a line break."""
    lines: List[str] = []
    for step in steps:
        lines.append(step_line(step))
        lines.extend(_CONTINUATION_INDENT + step_line(extra) for extra in step.ands)
        if getattr(step, "call_graph", None):
            lines.extend(["", "```realization", step.call_graph.block(), "```", ""])
    # A fence that closes the steps, as under a Background's Givens, is followed by what follows the steps, not a blank.
    if lines and lines[-1] == "":
        lines.pop()
    return [line + _LINE_BREAK if STEP_LINE.match(line) and index + 1 < len(lines) and STEP_LINE.match(lines[index + 1]) else line for index, line in enumerate(lines)]

