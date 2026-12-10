"""Python nodes: Python, then code, then the story model."""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.code_story_map import CodeEpic, CodeScenario, CodeStory, StorySyntax, unescaped
from cdd_guidance.practices.stories.model.story_map import Background, Step, StepType
from cdd_guidance.practices.stories.model.story_writing import OUTLINE_EXAMPLES, SCENARIO_EXAMPLES, actor_lines, scenario_examples_lines

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

# What a comment line of a scenario's block says when it carries the scenario's examples: their names, or their rows.
_EXAMPLES_SAID = re.compile(rf"(examples|{OUTLINE_EXAMPLES}|{SCENARIO_EXAMPLES}):\s")
# What a comment line above a story's block says when it names the actor the story points from.
_ACTOR_SAID = re.compile(r"Actor:\s")
# The step a Python step call opens, by the call's name.
_STEP_CALLS = {"given": ("Given", StepType.GIVEN), "when": ("When", StepType.WHEN), "then": ("Then", StepType.THEN), "and_": ("And", StepType.THEN), "but_": ("But", StepType.THEN)}


class PythonSyntax(StorySyntax):
    """How a Python story file writes stories: `with story(...)`, `with scenario(...)` and `with given(...)` blocks,
    a story's comment lines opening with `#`."""

    _CALL = re.compile(r'with (?P<kw>given|when|then|and_|but_)\("(?P<text>(?:\\.|[^"\\])*)"\)')
    scenario_pattern = re.compile(r'with scenario\("(?P<name>(?:\\.|[^"\\])*)"\)\s*:')
    import_pattern = re.compile(r"from\s+\S*examples\S*\s+import\s+(?P<names>.+)")
    description_mark = r"^#\s*"
    story_start = re.compile(r"(?=^# Story:)", re.M)
    story_mark = re.compile(r'with story\("')
    suffix = ".py"
    story_name_pattern = re.compile(r'with story\("(?P<name>[^"]+)"\)')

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
    """The lines a node of a Python story test was read from for an edit, the story test's writing, and the lines among
    them the read found the fact an edit writes on (``marked``), such as a story's actor or a scenario's examples."""

    lines: List[str]
    writing: Any
    marked: List[int] = field(default_factory=list)

    @classmethod
    def from_lines(cls, lines: List[str], writing: Any, said: Optional["re.Pattern"] = None) -> "SpanAsRead":
        """lines as read, each comment line whose words say what said matches marked."""
        read = cls(lines, writing)
        if said is not None:
            read.marked = [at for at, line in enumerate(lines) if said.match(read.comment_words(line) or "")]
        return read

    def comment_words(self, line: str) -> Optional[str]:
        """What line says as a comment in the story test's language; none when it is no comment."""
        mark, words = self.writing.language.line_comment, line.strip()
        return words[len(mark):].strip() if words.startswith(mark) else None

    def opening_rendered(self, opening: str) -> List[str]:
        """The lines as read, the first, which opens its block, written as opening at the indent it was read at."""
        return [f"{_indent_of(self.lines[0])}{opening}", *self.lines[1:]]

    def marked_rendered(self, lines: List[str], written: List[str], at: int) -> List[str]:
        """lines, the lines as read and written again, with the marked lines replaced by written, each a comment at
        the indent the first was read at; put in before the line at at, at its indent, when none was marked."""
        start, end = (self.marked[0], self.marked[-1] + 1) if self.marked else (at, at)
        indent = _indent_of(lines[start])
        return [*lines[:start], *(f"{indent}{self.writing.language.comment(line)}" for line in written), *lines[end:]]


def _indent_of(line: str) -> str:
    """The spaces line is indented by."""
    return line[: len(line) - len(line.lstrip())]


class PythonCodeLines:
    """*PythonCodeLines* is how a scenario or a step of a Python story test writes its own lines when an edit renders it
    through the Python adapter (*PersistentNode* ``_span_rendered``): its span is its block (*StoryTestBlock*), read
    from the ``with`` line that opens it (*SpanAsRead*), and rendered with that line as the story test's writing writes
    it and every other line of the block as read."""

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "StoryTestBlock":
        """Its block in the story test the knowledge graph places it in."""
        # The story test's blocks import the writing of the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

        node = self._graph_node
        return StoryTestBlock(node, texts, "python", node.practice.formats.adapter_class("python")().writing)


class PythonStep(PythonCodeLines, Step):
    """A step of a Python story test, written as a ``with given("...")`` block; an edit of what it says or the keyword it
    opens with writes the block's opening line again."""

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
        return span.opening_rendered(span.writing.step_block(read, "")[0])

    def span_edited(self, read: "PythonStep", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: what it says, and the keyword it opens with."""
        if operation != "step_said":
            raise OwnLinesNotWritten(self, operation)
        read.keyword, read.text = arguments["keyword"], arguments["text"]


class PythonScenario(PythonCodeLines, CodeScenario):
    """A scenario of a Python story test, written as a ``with scenario("...")`` block; a rename writes the block's
    opening line again, and its examples are written over the comment lines its block carries them on."""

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
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing, _EXAMPLES_SAID)
        return read

    def span_render(self, read: "PythonScenario") -> List[str]:
        """Its block as read, its opening line as the writing writes the scenario, and the comment lines its read found
        its examples on as the writing writes its examples."""
        span = read.span_as_read
        lines = span.opening_rendered(span.writing.scenario_block(read, "")[0])
        return span.marked_rendered(lines, scenario_examples_lines(read), 1) if span.marked else lines

    def span_edited(self, read: "PythonScenario", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name, or the examples its comment lines carry; a block that carries no
        examples comment has no place for them."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "examples_written" and read.span_as_read.marked:
            read.examples.clear()
            for name, value in arguments["examples"].items():
                read.examples[name] = value
            read.is_outline = arguments["is_outline"]
        else:
            raise OwnLinesNotWritten(self, operation)


class PythonStory(CodeStory):
    """A story of a Python story test, written as a ``with story("...")`` block under the comment lines that describe
    it; an edit of its actor writes its ``# Actor:`` comment line again. Its span is those comment lines and the line
    that opens its block."""

    scenario_class = PythonScenario
    syntax = PythonScenario.syntax

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> NodeLines:
        """The comment lines, in the story test's language, just above the line its block opens on, at place, and that
        line."""
        node = self._graph_node
        place = place or node.places["python"]
        lines = texts.of((Path(node.practice.reading.in_graph.source_root) / place.file).resolve())
        mark = node.practice.formats.adapter_class("python")().writing.language.line_comment
        top = place.line
        while top > 1 and lines[top - 2].strip().startswith(mark):
            top -= 1
        return NodeLines(node, texts, Location(place.file, top, place.line))

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonStory"]:
        """The story its block opens, with the actor its comment lines name, and the comment line that names it; none
        when the last line opens no story."""
        opened = _opened(lines[-1]) if lines else None
        if opened is None or opened[0] != "story":
            return None
        read = type(self)(opened[1], 1)
        read._read_description("\n".join(lines))
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing, _ACTOR_SAID)
        return read

    def span_render(self, read: "PythonStory") -> List[str]:
        """Its comment lines as read, the actor line its read found written as the writing writes it, put in just
        above the opening line when none was found, or taken out when it has no actor."""
        span = read.span_as_read
        return span.marked_rendered(span.lines, actor_lines(read, ""), len(span.lines) - 1)

    def span_edited(self, read: "PythonStory", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: the actor it points from, none for an empty one."""
        if operation != "change_actor":
            raise OwnLinesNotWritten(self, operation)
        read.actors = [arguments["actor"]] if arguments["actor"] else []


class PythonEpic(CodeEpic):
    story_class = PythonStory
