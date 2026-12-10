"""Python nodes: Python, then code, then the story model."""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.code_story_map import CodeEpic, CodeScenario, CodeStory, StorySyntax, unescaped
from cdd_guidance.practices.stories.model.story_map import Background, Step, StepType
from cdd_guidance.practices.stories.model.story_test_blocks import StoryBlockWithComments, StoryTestBlock, depth_of
from cdd_guidance.practices.stories.model.story_writing import OUTLINE_EXAMPLES, SCENARIO_EXAMPLES, actor_lines, scenario_examples_lines

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

# What a comment line of a scenario's block says when it carries the scenario's examples: their names, or their rows.
_EXAMPLES_SAID = re.compile(rf"(examples|{OUTLINE_EXAMPLES}|{SCENARIO_EXAMPLES}):\s")
# What a comment line above a story's block says when it names the actor the story points from.
_ACTOR_SAID = re.compile(r"Actor:\s")
# The step a Python step call opens, by the call's name.
_STEP_CALLS = {"given": ("Given", StepType.GIVEN), "when": ("When", StepType.WHEN), "then": ("Then", StepType.THEN), "and_": ("And", StepType.THEN), "but_": ("But", StepType.THEN)}


class PythonSyntax(StorySyntax):
    """How a Python story file writes stories: `with story(...)`, `with scenario(...)` and `with given(...)` blocks,
    a story's comment lines opening with `#`."""

    # A step call, its words in double or single quotes.
    _CALL = re.compile(r'with (?P<kw>given|when|then|and_|but_)\((?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q))[^\\])*)(?P=q)\)')
    scenario_pattern = re.compile(r'with scenario\((?P<q>["\'])(?P<name>(?:\\.|(?!(?P=q))[^\\])*)(?P=q)\)\s*:')
    import_pattern = re.compile(r"from\s+\S*examples\S*\s+import\s+(?P<names>.+)")
    description_mark = r"^#\s*"
    story_start = re.compile(r"(?=^# Story:)", re.M)
    story_mark = re.compile(r'with story\(["\']')
    suffix = ".py"
    story_name_pattern = re.compile(r'with story\((?P<q>["\'])(?P<name>(?:(?!(?P=q)).)+)(?P=q)\)')

    def backgrounds_in(self, content: str) -> List[Background]:
        match = re.search(r"with background\.(\w+)\s*:", content)
        if match is None:
            return []
        start = match.end()
        scenario = self.scenario_pattern.search(content, start)
        body = content[start:scenario.start()] if scenario else content[start:]
        background = Background(match.group(1), 1)
        background.steps = self.steps_in(body)
        return [background]

    def _calls_in(self, body: str) -> List[tuple]:
        calls = []
        for match in self._CALL.finditer(body):
            keyword = {"and_": "and", "but_": "but"}.get(match.group("kw"), match.group("kw"))
            calls.append((keyword, unescaped(match.group("text"))))
        return calls


def _opened(line: str) -> Optional[tuple]:
    """The call a ``with`` line opens and the words it is called with, such as ("when", "the Customer pays"); none for
    a line that opens no call with words."""
    try:
        statement = ast.parse(line.strip() + "\n    pass\n").body[0]
    except SyntaxError:
        return None
    if not isinstance(statement, ast.With):
        return None
    call = statement.items[0].context_expr
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.args and isinstance(call.args[0], ast.Constant)):
        return None
    return call.func.id, str(call.args[0].value)


@dataclass
class SpanAsRead:
    """The lines a node of a Python story test was read from for an edit, the story test's writing, the line that opens
    the node's block (``opening``), the lines among them the read found the fact an edit writes on (``marked``), such
    as a story's actor or a scenario's examples, and what an edit puts in, moves or takes out: a part's block put in
    among the parts of the block (``put``), a stretch of its parts moved before another part (``moved``), or the whole
    span taken out (``taken_out``)."""

    lines: List[str]
    writing: Any
    opening: int = 0
    marked: List[int] = field(default_factory=list)
    put: Optional[Tuple[int, List[str]]] = None
    moved: Optional[Tuple[int, int, int]] = None
    taken_out: bool = False

    @classmethod
    def from_lines(cls, lines: List[str], writing: Any, opening: int = 0, said: Optional["re.Pattern"] = None, said_in: Optional[range] = None) -> "SpanAsRead":
        """lines as read, opened at opening, each comment line among said_in whose words say what said matches
        marked."""
        read = cls(lines, writing, opening)
        if said is not None:
            read.marked = [at for at in (said_in or range(len(lines))) if said.match(read.comment_words(lines[at]) or "")]
        return read

    def comment_words(self, line: str) -> Optional[str]:
        """What line says as a comment in the story test's language; none when it is no comment."""
        mark, words = self.writing.language.line_comment, line.strip()
        return words[len(mark):].strip() if words.startswith(mark) else None

    @property
    def parts(self) -> List[Tuple[int, int]]:
        """The first and last line of each block written one level in from its opening line, such as a scenario's steps
        or a story's scenarios, counted from the span's first line; a part's last line is its last line not blank."""
        found: List[List[int]] = []
        depth = depth_of(self.lines[self.opening])
        inner = None
        for at in range(self.opening + 1, len(self.lines)):
            line = self.lines[at]
            if not line.strip():
                continue
            inner = inner if inner is not None else depth_of(line)
            if depth_of(line) <= depth:
                break
            if depth_of(line) == inner:
                found.append([at, at])
            elif found:
                found[-1][1] = at
        return [(start, end) for start, end in found]

    def part_put(self, block: List[str], after: Optional[int]) -> bool:
        """Put block, a part's lines as the writing writes them with no indentation, one level further in than the
        opening line, just after the part whose first line is after, else after the last part, else at the end of the
        block; whether it had a place, which a part no block begins at does not."""
        parts = self.parts
        if after is not None:
            ends = [end for start, end in parts if start == after]
            if not ends:
                return False
            end = ends[0]
        else:
            end = parts[-1][1] if parts else max(at for at in range(self.opening, len(self.lines)) if self.lines[at].strip())
        inner = _indent_of(self.lines[self.opening]) + self.writing.language.indent
        self.put = (end + 1, [f"{inner}{line}" if line else line for line in block])
        return True

    def parts_moved(self, first: int, last: int, before: int) -> bool:
        """Move the parts from the one that begins at first through the one that begins at last, with the lines up to
        the part after them, to just before the part that begins at before, every line of them as read; whether each is
        a part's first line. A move before one of the moved parts moves nothing."""
        parts = self.parts
        starts = [start for start, _ in parts]
        if not {first, last, before} <= set(starts) or last < first:
            return False
        if not first <= before <= last:
            after = starts.index(last) + 1
            self.moved = (first, starts[after] - 1 if after < len(starts) else parts[after - 1][1], before)
        return True

    def opening_rendered(self, opening: str) -> List[str]:
        """The lines as read, the one that opens its block written as opening at the indent it was read at."""
        return [*self.lines[: self.opening], f"{_indent_of(self.lines[self.opening])}{opening}", *self.lines[self.opening + 1:]]

    def marked_rendered(self, lines: List[str], written: List[str], at: int) -> List[str]:
        """lines, the lines as read and written again, with the marked lines replaced by written, each a comment at
        the indent the first was read at; put in before the line at at, at its indent, when none was marked."""
        start, end = (self.marked[0], self.marked[-1] + 1) if self.marked else (at, at)
        indent = _indent_of(lines[start])
        return [*lines[:start], *(f"{indent}{self.writing.language.comment(line)}" for line in written), *lines[end:]]

    def edit_rendered(self, lines: List[str]) -> List[str]:
        """lines, the lines as read and written again, with what the edit puts in, moves or takes out: nothing for a span
        taken out, else the part put in at its place, or the parts moved before the part they go before."""
        if self.taken_out:
            return []
        if self.moved is not None:
            start, end, before = self.moved
            block, rest = lines[start:end + 1], [*lines[:start], *lines[end + 1:]]
            at = before if before < start else before - len(block)
            return [*rest[:at], *block, *rest[at:]]
        if self.put is None:
            return lines
        at, block = self.put
        return [*lines[:at], *block, *lines[at:]]


def _indent_of(line: str) -> str:
    """The spaces line is indented by."""
    return line[: len(line) - len(line.lstrip())]


class PythonCodeLines:
    """*PythonCodeLines* is how a story, a scenario or a step of a Python story test writes its own lines when an edit
    renders it through the Python adapter (*PersistentNode* ``_span_rendered``): its span is its block
    (*StoryTestBlock*), read from the ``with`` line that opens it (*SpanAsRead*), and rendered with that line as the
    story test's writing writes it and every other line of the block as read, with a part put in or the block taken
    out as the edit says. Where each part of its block is written, read again after an edit, tells the knowledge graph
    where a part put in went (``parts_placed``)."""

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "StoryTestBlock":
        """Its block in the story test at place, else where the knowledge graph places it."""
        node = self._graph_node
        return StoryTestBlock(node, texts, "python", node.practice.formats.adapter_class("python")().writing, place)

    def parts_placed(self, lines: "StoryTestBlock", adapter: type) -> List[Location]:
        """Where each part of its block, lines, is written in the story test, as the adapter reads the block; none when
        the block opens no node of its kind."""
        read = self.span_read(lines.text, adapter)
        return [] if read is None else [lines.location_of(start, end) for start, end in read.span_as_read.parts]

    def _parts_moved(self, read: "PythonCodeLines", arguments: Dict[str, Any]) -> None:
        """Move read's parts from the one that begins at arguments' first through the one that begins at its last
        before the one that begins at its before, each counted from its span's first line; refused when one of them
        begins no part."""
        if not read.span_as_read.parts_moved(arguments["first"], arguments["last"], arguments["before"]):
            raise OwnLinesNotWritten(self, "parts_moved")

    def _taken_out(self, read: "PythonCodeLines", operation: str) -> bool:
        """Whether operation takes read's block out, marking it so."""
        read.span_as_read.taken_out = operation == "remove"
        return read.span_as_read.taken_out


class PythonStep(PythonCodeLines, Step):
    """A step of a Python story test, written as a ``with given("...")`` block; an edit of what it says or the keyword it
    opens with writes the block's opening line again, and a removal takes the block out."""

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonStep"]:
        """The step its block opens, with the keyword and words its call says; none when the block opens no step."""
        opened = _opened(lines[0]) if lines else None
        if opened is None or opened[0] not in _STEP_CALLS:
            return None
        keyword, step_type = _STEP_CALLS[opened[0]]
        read = type(self)(opened[1], step_type)
        read.keyword = keyword
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing)
        return read

    def span_render(self, read: "PythonStep") -> List[str]:
        """Its block as read, its opening line as the writing writes the step."""
        span = read.span_as_read
        return span.edit_rendered(span.opening_rendered(span.writing.step_block(read, "")[0]))

    def span_edited(self, read: "PythonStep", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: what it says, and the keyword it opens with, or its block taken out."""
        if operation == "step_said":
            read.keyword, read.text = arguments["keyword"], arguments["text"]
        elif not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


class PythonScenario(PythonCodeLines, CodeScenario):
    """A scenario of a Python story test, written as a ``with scenario("...")`` block; a rename writes the block's
    opening line again, its examples are written over the comment lines its block carries them on, a step added is
    put in after its last step and a step chained onto another just after the last step of that chain, and a removal
    takes the block out."""

    syntax = PythonSyntax()
    step_class = PythonStep

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonScenario"]:
        """The scenario its block opens, called as its call says, with the examples its comment lines carry; none when
        the block opens no scenario."""
        opened = _opened(lines[0]) if lines else None
        if opened is None or opened[0] != "scenario":
            return None
        read = type(self)(opened[1])
        read._take_example_rows("\n".join(lines))
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing, 0, _EXAMPLES_SAID, range(1, len(lines)))
        return read

    def span_render(self, read: "PythonScenario") -> List[str]:
        """Its block as read, its opening line as the writing writes the scenario, the comment lines its read found its
        examples on as the writing writes its examples, and what the edit puts in or takes out."""
        span = read.span_as_read
        lines = span.opening_rendered(span.writing.scenario_block(read, "")[0])
        return span.edit_rendered(span.marked_rendered(lines, scenario_examples_lines(read), 1) if span.marked else lines)

    def span_edited(self, read: "PythonScenario", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the examples its comment lines carry, which a block that carries no
        examples comment has no place for; a step put in after the part that begins at after, else after its last
        step; or its block taken out."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "examples_written" and read.span_as_read.marked:
            read.examples.clear()
            for name, value in arguments["examples"].items():
                read.examples[name] = value
            read.is_outline = arguments["is_outline"]
        elif operation == "step_put":
            if not read.span_as_read.part_put(read.span_as_read.writing.step_block(arguments["step"], ""), arguments.get("after")):
                raise OwnLinesNotWritten(self, operation)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        elif not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


class PythonStory(PythonCodeLines, CodeStory):
    """A story of a Python story test, written as a ``with story("...")`` block under the comment lines that describe
    it, which is its span; an edit of its actor writes its ``# Actor:`` comment line again, and a scenario added is put
    in after its last scenario."""

    scenario_class = PythonScenario
    syntax = PythonScenario.syntax

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "StoryTestBlock":
        """The comment lines, in the story test's language, just above the line its block opens on at place, else where
        the knowledge graph places it, and its block."""
        node = self._graph_node
        return StoryBlockWithComments(node, texts, "python", node.practice.formats.adapter_class("python")().writing, place)

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonStory"]:
        """The story its block opens, below the comment lines that describe it, with the actor they name and the line
        that names it; none when the first line after them opens no story."""
        writing = adapter().writing
        opening = next((at for at, line in enumerate(lines) if not line.strip().startswith(writing.language.line_comment)), len(lines))
        opened = _opened(lines[opening]) if opening < len(lines) else None
        if opened is None or opened[0] != "story":
            return None
        read = type(self)(opened[1], 1)
        read._read_description("\n".join(lines[:opening]))
        read.span_as_read = SpanAsRead.from_lines(lines, writing, opening, _ACTOR_SAID, range(opening))
        return read

    def span_render(self, read: "PythonStory") -> List[str]:
        """Its comment lines and block as read, the actor line its read found written as the writing writes it, put in
        just above the opening line when none was found, or taken out when it has no actor; and a scenario put in."""
        span = read.span_as_read
        return span.edit_rendered(span.marked_rendered(span.lines, actor_lines(read, ""), span.opening))

    def span_edited(self, read: "PythonStory", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: the actor it points from, none for an empty one; or a scenario put in after
        its last scenario."""
        if operation == "change_actor":
            read.actors = [arguments["actor"]] if arguments["actor"] else []
        elif operation == "scenario_put":
            read.span_as_read.part_put(read.span_as_read.writing.scenario_block(arguments["scenario"], ""), None)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        else:
            raise OwnLinesNotWritten(self, operation)


class PythonEpic(CodeEpic):
    story_class = PythonStory
