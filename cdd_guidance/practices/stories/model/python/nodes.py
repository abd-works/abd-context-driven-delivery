"""Python nodes: Python, then code, then the story model."""
from __future__ import annotations

import ast
import re
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.code_story_map import CodeEpic, CodeScenario, CodeStory, StorySyntax, unescaped
from cdd_guidance.practices.stories.model.story_map import Background, Step, StepType
from cdd_guidance.practices.stories.model.story_test_blocks import StoryBlockWithComments, StoryTestBlock
from cdd_guidance.practices.stories.model.story_test_spans import SpanAsRead, StoryTestLines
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


class PythonCodeLines(StoryTestLines):
    """*PythonCodeLines* is how a story, a scenario or a step of a Python story test writes its own lines when an edit
    renders it through the Python adapter (*PersistentNode* ``_span_rendered``): its span is its block
    (*StoryTestBlock*), read from the ``with`` line that opens it (*SpanAsRead*), and rendered with that line as the
    story test's writing writes it and every other line of the block as read, with a part put in, moved or the block
    taken out as the edit says (*StoryTestLines*)."""

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "StoryTestBlock":
        """Its block in the story test at place, else where the knowledge graph places it."""
        node = self._graph_node
        return StoryTestBlock(node, texts, "python", node.practice.formats.adapter_class("python")().writing, place)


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
    it, which is its span; a rename writes its block's opening line and its ``# Story:`` comment line again, an edit of
    its actor its ``# Actor:`` comment line, and a scenario added is put in after its last scenario."""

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
        """Its comment lines and block as read, its opening line and the comment line naming it as the writing writes
        them, the actor line its read found written as the writing writes it, put in just above the opening line when
        none was found, or taken out when it has no actor; and a scenario put in or its scenarios moved."""
        span = read.span_as_read
        lines = span.named_rendered(span.opening_rendered(span.writing.story_open(read)[-1]), read.name)
        return span.edit_rendered(span.marked_rendered(lines, actor_lines(read, ""), span.opening))

    def span_edited(self, read: "PythonStory", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the actor it points from, none for an empty one; a scenario put in
        after its last scenario; or its scenarios moved."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "change_actor":
            read.actors = [arguments["actor"]] if arguments["actor"] else []
        elif operation == "scenario_put":
            read.span_as_read.part_put(read.span_as_read.writing.scenario_block(arguments["scenario"], ""), None)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        else:
            raise OwnLinesNotWritten(self, operation)


class PythonEpic(CodeEpic):
    story_class = PythonStory
