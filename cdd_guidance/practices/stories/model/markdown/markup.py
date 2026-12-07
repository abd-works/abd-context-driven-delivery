"""How the markdown story formats mark up text and steps: names without their links, backticks, and emphasis, and a
step as the `*Given* a cart` line it is read from and written as."""

from __future__ import annotations

import re
from typing import Dict, List, NamedTuple, Optional

from cdd_guidance.practices.stories.model.markdown.links import unlink
from cdd_guidance.practices.stories.model.story_map import Example, Step
from harness.markdown.identity_mark import IdentityMark

_BOLD_TERM = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_VALUE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
# An underlined term written as a link, ++[cart](domain-model.md#cart-…)++: the label is the term the step names.
_LINKED_TERM = re.compile(r"\+\+\[([^\]\n]+)\]\([^)\n]*\)\+\+")
_STEP_CONTINUATION = re.compile(r"^(And|But)\s+", re.IGNORECASE)
TABLE_LINE = re.compile(r"^\s*\|(.+)\|\s*$")
# A step line as markdown writes one: `*Given* a cart`.
STEP_LINE = re.compile(r"^\s*\*(Given|When|Then|And|But)\*\s")


def strip_backticks(text: str) -> str:
    """The text without the backticks wrapped around it."""
    s = text.strip()
    while s.startswith("`") and s.endswith("`") and len(s) >= 2:
        s = s[1:-1].strip()
    return s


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


class ExampleRowLine(NamedTuple):
    """The line an example row was read from, as written, the headers of the table it sits in, and the links to a
    model's headings its group heading and header row write, by the heading's words."""

    line: str
    headers: List[str]
    links: Dict[str, List[str]] = {}

    @property
    def identity(self) -> str:
        """The identity the row's mark names as read; empty when it carried none."""
        return IdentityMark(self.line).identity

    def written(self, cells: Dict[str, str], read: Dict[str, str], identity: str) -> str:
        """The line with each cell whose value differs from read written as cells says it, every other cell, the
        indent and the line ending as read, carrying identity, the example's own, as its mark."""
        mark = IdentityMark(self.line)
        found = TABLE_LINE.match(mark.words)
        read_cells = [cell.strip() for cell in found.group(1).split("|")] if found else []
        kept = [index < len(read_cells) and cells.get(header, "") == read.get(header, "") for index, header in enumerate(self.headers)]
        written = [read_cells[index] if kept[index] else cells.get(header, "").replace("|", "/") for index, header in enumerate(self.headers)]
        indent = mark.words[: len(mark.words) - len(mark.words.lstrip())]
        ending = self.line[len(self.line.rstrip("\r\n")):]
        return IdentityMark(f"{indent}| {' | '.join(written)} |{ending}").on(identity)


class MarkdownExample(Example):
    """An example read from a row of a markdown examples table. It keeps the row's line and its table's headers, so an
    unchanged example is written back as read, an edited one changes only the cells the edit changed, and one taken off
    its scope writes no line. The links its table's headings write save with the graph (``heading_links``), so the
    example is linked to the class each one names."""

    graph_facts = (*Example.graph_facts, "heading_links")

    def __init__(self, name: str, fields: "Dict[str, str] | str", read: ExampleRowLine) -> None:
        super().__init__(name, fields)
        self.read = read
        self.read_row: Dict[str, str] = dict(self.row)

    @property
    def heading_links(self) -> Dict[str, List[str]]:
        """The links to a model's headings its table's group heading and header row write, by the heading's words."""
        return self.read.links

    def line(self) -> str:
        """Its row as it stands now: the line it was read from while no cell under its headers changed and it carries
        the identity the line was read with, the line with the changed cells and its identity written anew otherwise,
        such as a row given its identity once, and nothing once it has left its scope."""
        if self.parent is None:
            return ""
        row = self.row
        if self.identity == self.read.identity and all(row.get(header, "") == self.read_row.get(header, "") for header in self.read.headers):
            return self.read.line
        return self.read.written(row, self.read_row, self.identity)

    def clone(self) -> "MarkdownExample":
        """A copy that still writes the row it was read from, carrying its identity."""
        copied = type(self)(self.name, dict(self.value) if isinstance(self.value, dict) else self.value, self.read)
        copied.sequential_order, copied.scope, copied.read_row = self.sequential_order, self.scope, dict(self.read_row)
        copied.identity = self.identity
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
        return STEP_LINE.sub("", IdentityMark(self.markdown_line[2]).words).strip()

    def line_as_read(self) -> Optional[str]:
        """The line this step was read from, carrying the step's identity, while its keyword and text are unchanged;
        otherwise None."""
        if self.markdown_line is None or self.markdown_line[:2] != (self.keyword, self.text):
            return None
        return IdentityMark(self.markdown_line[2]).on(self.identity)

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

