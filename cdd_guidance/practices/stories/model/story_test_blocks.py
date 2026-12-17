"""StoryTestBlocks: the blocks of the story tests in one code format that write the nodes of a story map, each found at
the place the knowledge graph holds its node at in that format, and written on its own lines, every other line of the
file as it was."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Iterable, Iterator

from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.rendered_over import RenderedOver

from cdd_guidance.practices.stories.model.story_calls import story_calls
from cdd_guidance.practices.stories.model.story_test_kept import StoryTestKept

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_writing import StoryWriting


class StoryTestBlock(NodeLines):
    """*StoryTestBlock* is the block of code one node of a story map is written as in a story test, such as a
    scenario's `with scenario("Add one book"):` and every line indented under it, or a shared story file's decorated
    function, `@shared_stories.scenario(...)` over `def _(s):` and its body: from the line the knowledge graph
    places the node at in the code format now (``Node.places``), or the place it is given, such as the story call a
    story is headed under, down to the last line indented further than that one. Its writes change only those lines,
    and move the places of every other node the graph read from the file, as *NodeLines* does, a render that moves a
    stretch of its lines written as that move; a node's adapter renders what an edit puts in, moves or takes out of it."""

    def __init__(self, node: Node, texts: FileTexts, format: str, writing: StoryWriting, place: Location | None = None, again_in: str = "") -> None:
        # The second story test of the format that writes the node too, when its block is the one there.
        self._again_in = again_in
        self._format = format
        super().__init__(node, texts, place or self._place_held(node))
        self._writing = writing
        # The place it was given, which it keeps; none to follow the place the graph holds the node at as edits move it.
        self._given = place

    @property
    def node(self) -> Node:
        """The node of the knowledge graph its block writes."""
        return self._node

    @property
    def format(self) -> str:
        """The code format of the story test its block is in."""
        return self._format

    @property
    def line(self) -> int:
        """The line its block opens on: at the place it was given, else as the knowledge graph places its node now."""
        return self._at.line or 0

    @property
    def at(self) -> Location:
        """Where its block is written now: the place it was given, else the one the knowledge graph holds."""
        return self._at

    @property
    def file(self) -> str:
        """The story test its block is in."""
        return self._at.file

    @property
    def path(self) -> str:
        """The path of the node on the knowledge graph its block writes."""
        return self._node.path

    def moved_before(self, other: StoryTestBlock) -> None:
        """Move its block before other's, a block of the same story test, every node of the file moved with its lines,
        and the blank lines that part one block from the next kept between them: with the blank lines after it, when
        anything follows it; else, as the last block of the file, alone, then the blank lines that stood above it after
        it, so the file ends as it did (issue 286)."""
        start, end = self._span
        target = other._span[0]
        lines = self._stripped
        after = end
        while after < len(lines) and not lines[after].strip():
            after += 1
        if after < len(lines):
            self._lines_moved(start, after, target)
            return
        above = start - 1
        while above >= 1 and not lines[above - 1].strip():
            above -= 1
        self._lines_moved(start, end, target)
        held = end - start + 1
        if above + 1 < start and target < start:
            self._lines_moved(above + 1 + held, end, target + held)

    def _lines_moved(self, start: int, end: int, target: int) -> None:
        """Lines start to end of its file moved before line target, every node of the file moved with its lines."""
        place = Location(self.file, start, end)
        NodeLines(self._node, self._texts, place).move_before(NodeLines(self._node, self._texts, Location(self.file, target, target)))

    def location_of(self, start: int, end: int) -> Location:
        """Where lines start to end of its span, counted from its first line, are written in the story test."""
        first, _ = self._span
        return Location(self._file, first + start, first + end)

    def rendered_over(self, before: list[str], after: list[str]) -> bool:
        """Write after over its own lines as *NodeLines* does. A block rendered as nothing is taken out with the blank
        lines that parted it from the one above (``taken_out_apart``), so those around it stay parted as they were."""
        if after:
            return super().rendered_over(before, after)
        self.taken_out_apart()
        return True

    def rendered_keeping(self, before: list[str], after: list[str], given_up: list[str]) -> bool:
        """Write after over its own lines (``rendered_over``), given_up the lines of them the edit takes out or writes
        anew. The file is first worked out as it would be, and left as it was when it would lose anything else a person
        wrote (*StoryTestKept* ``refuse_lost``, *StoryTestLeft*)."""
        left = self._rendered(before, after)
        if left is None:
            return False
        start, end = self._span
        held = self._stripped
        above, below = held[:start - 1], held[end:]
        taken = given_up if after else held[start - 1:end]
        named = self._scenario_named(held)
        kept = StoryTestKept(held, [*above, *left, *below], self._is_python)
        if not after and not kept.still_reads:
            # Taken out of a block that holds nothing else, which its language needs something in.
            left = [f"{held[start - 1][:len(held[start - 1]) - len(held[start - 1].lstrip())]}{line}" for line in self._writing.empty_block]
            kept = StoryTestKept(held, [*above, *left, *below], self._is_python)
        kept.refuse_lost(taken, [named] if named else [])
        if not after and left:
            self._replace(start, end, left)
            return True
        further_in = _before_moved_out(before, after)
        written = self.rendered_over(before, further_in)
        if further_in != after:
            first, _ = self._span
            for at, (there, line) in enumerate(zip(further_in, after)):
                if there != line:
                    self._replace(first + at, first + at, [line])
        return written

    @property
    def _is_python(self) -> bool:
        return self._writing.language.line_comment == "#"

    def _scenario_named(self, held: list[str]) -> str:
        """The scenario its block opens, whose name an edit may change; empty for a block that opens none."""
        start, end = self._span
        calls = story_calls("\n".join(held[start - 1:end]), self._is_python) if self._reads(held[start - 1:end]) else []
        return calls[0].said or "" if calls and calls[0].verb == "scenario" else ""

    def _reads(self, lines: list[str]) -> bool:
        return StoryTestKept([], lines, self._is_python).reads_after

    def _rendered(self, before: list[str], after: list[str]) -> list[str] | None:
        """Its own lines as ``rendered_over`` would leave them; none when a changed line is written nowhere in them."""
        if not after:
            return []
        edits = RenderedOver(before, self.text).edits(after)
        if edits is None:
            return None
        moved, changes = edits
        lines = list(self.text)
        if moved is not None:
            start, end, target = moved
            block, rest = lines[start:end], [*lines[:start], *lines[end:]]
            at = target if target <= start else target - (end - start)
            lines = [*rest[:at], *block, *rest[at:]]
        for start, end, written in changes:
            lines[start:end] = written
        return lines

    def names_declared(self, declared: type) -> None:
        """Declare each name its lines call that the story test does not, as declared, its language's *DeclaredNames*,
        writes it; no line of the story test moves."""
        text = "".join(self._file_lines)
        written = declared(text, *self._span).text
        if written != text:
            self.rewrite_file(written)

    def put_beside(self, block: list[str]) -> Location:
        """Put block, the lines of another node beside this one, such as a story's new scenario in a shared story file,
        in after its own, two blank lines parting them, every line below moved down; where block is written."""
        start, end = self._span
        self._replace(end + 1, end, ["", "", *block])
        return Location(self._file, end + 3, end + 2 + len(block))

    @property
    def _at(self) -> Location:
        return self._given or self._place_held(self._node)

    def _place_held(self, node: Node) -> Location:
        if not self._again_in:
            return node.places[self._format]
        return next(place for place in node.practice.reading.written_again_at(node, self._format) if place.file == self._again_in)

    @property
    def _file(self) -> str:
        return self._at.file

    @property
    def _span(self) -> tuple[int, int]:
        start = self.line
        lines = self._stripped
        depth = depth_of(lines[start - 1])
        end = opened_through(lines, start, self._writing.language.line_comment)
        for number, line, goes_on in self._lines_below(end):
            if not goes_on and depth_of(line) <= depth:
                break
            end = number
        return start, end

    def _lines_below(self, start: int) -> Iterator[tuple[int, str, bool]]:
        """Each line below start that is not blank, with its number and whether it goes on with a text opened above it
        (``inside_long_texts``), read from its block's own opening on."""
        lines = self._stripped[start - 1:]
        for number, (line, goes_on) in enumerate(zip(lines, inside_long_texts(lines, self._writing.language.line_comment)), start):
            if number > start and line.strip():
                yield number, line, goes_on


def _before_moved_out(before: list[str], after: list[str]) -> list[str]:
    """after with each line it only writes less far in than before written as far in as before has it, so the lines taken
    out around them are written first, and every node written on those lines keeps its place in them."""
    if not {line.strip() for line in set(after) - set(before)} & {line.strip() for line in before} - {""}:
        return after
    held = list(after)
    for start, at, size in SequenceMatcher(None, [line.strip() for line in before], [line.strip() for line in after], autojunk=False).get_matching_blocks():
        held[at:at + size] = before[start:start + size]
    return held


class StoryBlockWithComments(StoryTestBlock):
    """*StoryBlockWithComments* is a story's block in a story test with the comment lines just above it that describe
    the story, such as `# Actor: Shopper`, each a comment in the story test's language."""

    @property
    def _span(self) -> tuple[int, int]:
        start, end = super()._span
        lines = self._stripped
        mark = self._writing.language.line_comment
        while start > 1 and lines[start - 2].strip().startswith(mark):
            start -= 1
        return start, end


class BraceBlock(StoryTestBlock):
    """*BraceBlock* is the block one node of a story map is written as in a story test in a brace language, TypeScript or
    JavaScript: a call whose callback holds its lines, such as `scenario("Add one book", ({ when }) => {`, down to the
    line that closes it, `});`, and the calls chained onto it (`}).and("...", () => {`). A step chained onto another
    is its chained call alone, from the line that opens it, and the closing line above when the call opens a line of
    its own, down to the line that closes its callback, or the call when a formatter wrapped it."""

    @property
    def _span(self) -> tuple[int, int]:
        start, lines = self.line, self._stripped
        opening = lines[start - 1]
        if _CHAINED_CALL.match(opening.strip()):
            return self._chained_span(start, lines)
        depth, end = depth_of(opening), start
        for number, line, goes_on in self._lines_below(start):
            at = depth_of(line)
            if not goes_on and (at < depth or (at == depth and not line.strip().startswith(_CLOSING))):
                break
            end = number
            if not goes_on and at == depth and line.strip().endswith(";"):
                break
        return start, end

    def _chained_span(self, start: int, lines: list[str]) -> tuple[int, int]:
        """A chained call's lines: from the line that opens it, or the closing line above when it opens a line of its
        own, down to the line at its depth that closes its callback, or a call wrapped over lines."""
        depth, end = depth_of(lines[start - 1]), start
        for number, line, goes_on in self._lines_below(start):
            end = number
            if not goes_on and depth_of(line) <= depth and line.strip().startswith(("}", ")")):
                break
        above = next((number for number in range(start - 1, 0, -1) if lines[number - 1].strip()), start)
        return (above if lines[start - 1].strip().startswith(".") else start), end


class BraceBlockWithComments(BraceBlock):
    """*BraceBlockWithComments* is a story's block in a story test in a brace language with the doc comment above it
    that describes the story (`/** ... * Actor: Shopper ... */`), and any line comment or blank line between them; where
    none does, with the line right above it that carries the examples its scenarios share."""

    @property
    def _span(self) -> tuple[int, int]:
        start, end = super()._span
        lines = self._stripped
        above = start - 1
        while above >= 1 and (not lines[above - 1].strip() or lines[above - 1].strip().startswith("//")):
            above -= 1
        if above < 1 or not lines[above - 1].strip().endswith("*/"):
            return next((at for at in range(above + 1, start) if all(line.strip().startswith(f"// {SHARED_EXAMPLES}") for line in lines[at - 1:start - 1])), start), end
        while above > 1 and not lines[above - 1].strip().startswith("/*"):
            above -= 1
        return above, end


# What the comment line that carries the examples a story's scenarios share opens with.
SHARED_EXAMPLES = "background-examples:"
# A line that opens a step chained onto the one before it: `.and(`, `.but(`, or the closing `})` of the step before, `)`
# where a formatter wrapped that one.
_CHAINED_CALL = re.compile(r"^(?:\}?\)\s*)?\.(?:and|but)\(", re.IGNORECASE)
# The line that opens the callback of a call in a brace language.
_CALLBACK_OPENS = re.compile(r"=>\s*\{\s*$")
# What the next thing on a line is that may open a text of several lines, its mark named: a comment and a text closed on
# the line open none, whatever marks they hold.
_CLOSED_TEXTS = r""""(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'"""
_LONG_TEXT_OPENS = {
    "#": re.compile(rf"""#.*|(?P<mark>\"{{3}}|'{{3}})|{_CLOSED_TEXTS}"""),
    "//": re.compile(rf"""//.*|/\*.*?\*/|(?P<mark>`)|{_CLOSED_TEXTS}"""),
}
# How a line that closes a callback, or chains onto one, begins.
_CLOSING = ("}", ")", ".")


def opened_through(lines: list[str], start: int, comment_mark: str) -> int:
    """The last line that opens the block line start begins: start itself for `with scenario(...):`, the line that closes
    the call or opens its callback where a formatter wrapped it, and the `def _(s):` under a shared story file's
    `@shared_stories.scenario(...)`, its decorators and its `def` all at one depth."""
    number = start
    while number < len(lines) and lines[number - 1].strip().startswith("@"):
        number = call_through(lines, number, comment_mark) + 1
    return call_through(lines, number, comment_mark)


def call_through(lines: list[str], start: int, comment_mark: str) -> int:
    """The line the call that opens on line start is closed on, or its callback opened on in a brace language; start
    for one never closed."""
    no_code, depth = _LONG_TEXT_OPENS["#" if comment_mark == "#" else "//"], 0
    for number in range(start, len(lines) + 1):
        code = no_code.sub("", lines[number - 1])
        # What closes the call before it, as where a step is chained onto one, opens none of this one.
        code = code.lstrip(" \t}])") if number == start else code
        depth += code.count("(") - code.count(")")
        if depth <= 0 or (comment_mark != "#" and _CALLBACK_OPENS.search(code)):
            return number
    return start


def inside_long_texts(lines: Iterable[str], comment_mark: str) -> Iterator[bool]:
    """Whether each of lines, in order, goes on with a text opened on a line above it, such as a page a story test
    writes between triple quotes, or between backticks where comment_mark is a brace language's: how far in it stands
    says nothing of the block it is in."""
    opens = _LONG_TEXT_OPENS["#" if comment_mark == "#" else "//"]
    opened = ""
    for line in lines:
        yield bool(opened)
        at = 0
        while at < len(line):
            if opened:
                closed = re.compile(rf"(?:\\.|(?!{opened})[^\\])*{opened}").match(line, at)
                if closed is None:
                    break
                opened, at = "", closed.end()
                continue
            found = opens.search(line, at)
            if found is None:
                break
            opened, at = found.group("mark") or "", found.end()


def depth_of(line: str) -> int:
    """How far line is indented, a tab counted as the spaces it takes."""
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())
