"""Python nodes: Python, then code, then the story model."""
from __future__ import annotations

import ast
import re
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, NamedTuple, Optional, Tuple

from harness.annotations.name import Name
from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.code_story_map import CodeEpic, CodeScenario, CodeStory, StorySyntax, unescaped
from cdd_guidance.practices.stories.model.declared_names import PythonDeclaredNames
from cdd_guidance.practices.stories.model.story_map import Background, Step, StepType, actors_in
from cdd_guidance.practices.stories.model.story_test_blocks import StoryBlockWithComments, StoryTestBlock, call_through, depth_of, inside_long_texts, opened_through
from cdd_guidance.practices.stories.model.story_test_spans import EXAMPLES_SAID, SpanAsRead, StoryTestLines
from cdd_guidance.practices.stories.model.story_writing import actor_lines, scenario_examples_lines

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

# What a comment line above a story's block says when it names the actor the story points from.
_ACTOR_SAID = re.compile(r"Actor:\s")
# The step a Python step call opens, by the call's name.
_STEP_CALLS = {"given": ("Given", StepType.GIVEN), "when": ("When", StepType.WHEN), "then": ("Then", StepType.THEN), "and_": ("And", StepType.THEN), "but_": ("But", StepType.THEN)}


class PythonSyntax(StorySyntax):
    """How a Python story file writes stories: `with story(...)`, `with scenario(...)` and `with given(...)` blocks,
    a story's comment lines opening with `#`."""

    # A step call, its words in double or single quotes, on a line of their own where a formatter wrapped it.
    _CALL = re.compile(r'with (?P<kw>given|when|then|and_|but_)\(\s*(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q))[^\\])*)(?P=q),?\s*\)')
    scenario_pattern = re.compile(r'with scenario\(\s*(?P<q>["\'])(?P<name>(?:\\.|(?!(?P=q))[^\\])*)(?P=q),?\s*\)\s*:')
    import_pattern = re.compile(r"from\s+\S*examples\S*\s+import\s+(?P<names>.+)")
    description_mark = r"^#\s*"
    story_start = re.compile(r"(?=^# Story:)", re.M)
    story_mark = re.compile(r'with story\(\s*["\']')
    suffix = ".py"
    story_name_pattern = re.compile(r'with story\(\s*(?P<q>["\'])(?P<name>(?:(?!(?P=q)).)+)(?P=q),?\s*\)')

    _BACKGROUND = re.compile(r"with background\.(?P<scope>\w+)\s*:")

    def backgrounds_in(self, content: str) -> List[Background]:
        """Each background content writes itself, none of a scenario in it, with its givens, those of a scenario in its
        block left out."""
        lines = content.splitlines()
        scenarios = [*_blocks(lines, self.scenario_pattern)]
        found: List[Background] = []
        for opened, start, end in _blocks(lines, self._BACKGROUND):
            if any(first < start < last for _, first, last in scenarios):
                continue
            background = Background(opened.group("scope"), len(found) + 1)
            background.steps = self.steps_in("\n".join(line for at, line in enumerate(lines[start:end], start) if not any(first <= at < last for _, first, last in scenarios)))
            found.append(background)
        return found

    def of_scenario(self, body: str) -> Tuple[str, str]:
        """The backgrounds body, the text after a scenario's name up to the next scenario's, writes among its steps, and
        body without them and without what follows its block, such as a background of its story."""
        lines = body.splitlines()
        first = next((at for at, line in enumerate(lines) if _is_code(line)), len(lines))
        inner = depth_of(lines[first]) if first < len(lines) else 0
        own_end = next((at for at, goes_on in enumerate(inside_long_texts(lines, "#")) if at > first and not goes_on and _is_code(lines[at]) and depth_of(lines[at]) < inner), len(lines))
        taken = {at for _, start, end in _blocks(lines[:own_end], self._BACKGROUND) for at in range(start, end)}
        return tuple("\n".join(line for at, line in enumerate(lines[:own_end]) if (at in taken) is wanted) for wanted in (True, False))

    def _calls_in(self, body: str) -> List[tuple]:
        calls = []
        for match in self._CALL.finditer(body):
            keyword = {"and_": "and", "but_": "but"}.get(match.group("kw"), match.group("kw"))
            calls.append((keyword, unescaped(match.group("text"))))
        return calls


def _is_code(line: str) -> bool:
    return bool(line.strip()) and not line.lstrip().startswith("#")


def _blocks(lines: List[str], opening: re.Pattern) -> Iterator[Tuple[re.Match, int, int]]:
    """Each block of lines a line opening matches opens: what it matched, its first line, and the one after its last."""
    goes_on = list(inside_long_texts(lines, "#"))
    for start, line in enumerate(lines):
        opened = None if goes_on[start] or not _is_code(line) else opening.search(line)
        if opened is not None:
            after = next((at for at in range(start + 1, len(lines)) if not goes_on[at] and _is_code(lines[at]) and depth_of(lines[at]) <= depth_of(line)), len(lines))
            yield opened, start, after


class WithCall(NamedTuple):
    """The call the ``with`` line of a block opens, on one line or several: its name, the words it is called with, and
    where the call from its name through its words stands in the text of those lines, such as "when", "the Customer
    pays" and that of ``when("the Customer pays"``."""

    call: str
    words: str
    at: tuple[int, int]

    @classmethod
    def read(cls, lines: List[str]) -> Optional["WithCall"]:
        """The call the first of lines, a block's, opens; none for one that opens no call with words."""
        opening = "\n".join(_opening_of(lines))
        try:
            statement = ast.parse(opening.strip() + "\n    pass\n").body[0]
        except (SyntaxError, IndexError):
            return None
        if not isinstance(statement, ast.With):
            return None
        call = statement.items[0].context_expr
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.args and isinstance(call.args[0], ast.Constant)):
            return None
        said, text = call.args[0], opening.lstrip()
        starts = [0, *(at + 1 for at, each in enumerate(text) if each == "\n")]
        first, last = (starts[line - 1] + _characters(text[starts[line - 1]:], column) for line, column in ((call.lineno, call.col_offset), (said.end_lineno, said.end_col_offset)))
        off = len(opening) - len(text)
        return cls(call.func.id, str(said.value), (off + first, off + last))

    def written_as(self, span: SpanAsRead, opening: str) -> List[str]:
        """span's lines with its call saying what opening, the line the story test's writing opens the block with, says:
        the line written as opening, or only the call's name and its words where a formatter wrapped the call."""
        if span.opened == span.opening + 1:
            return span.opening_rendered(opening)
        written = WithCall.read([opening])
        if written is None or (written.call, written.words) == (self.call, self.words):
            return list(span.lines)
        held = "\n".join(span.lines[span.opening:span.opened])[slice(*self.at)]
        between = re.match(r"\w+(\(\s*)", held).group(1)
        said = opening[slice(*written.at)]
        return span.call_said(self.at, f"{written.call}{between}{said[len(written.call) + 1:]}")


def _characters(line: str, column: int) -> int:
    """How many characters of line column, counted in bytes as a syntax tree counts it, is."""
    return len(line.encode("utf-8")[:column].decode("utf-8"))


def _opening_of(lines: List[str]) -> List[str]:
    """The lines a formatter wrapped the first of lines, a block's, over: that one alone where the call stands on it."""
    if not lines or lines[0].strip().startswith("#"):
        return lines[:1]
    return lines[:opened_through(lines, 1, "#")]


class FunctionDecorator:
    """*FunctionDecorator* is the decorator a shared story file opens one scenario's or one step's function with,
    ``@shared_stories.scenario("Open Any Board", "Open a whiteboard's board")`` or ``@s.then("the board opens")``: what
    it is called on, the call's name, the story it names before the scenario, and the scenario's or step's words, its
    last word."""

    def __init__(self, target: str, call: str, story: Optional[str], name: str) -> None:
        self.target, self.call, self.story, self.name = target, call, story, name

    @classmethod
    def read(cls, lines: List[str]) -> Optional["FunctionDecorator"]:
        """The decorator the first of lines writes, on that line or on those a formatter wrapped it over; none for a line
        that is no decorator calling a method of a name with words."""
        if not lines or not lines[0].strip().startswith("@"):
            return None
        written = lines[:call_through(lines, 1, "#")]
        try:
            function = ast.parse("\n".join(written).strip() + "\ndef _():\n    pass\n").body[0]
        except SyntaxError:
            return None
        call = function.decorator_list[0] if isinstance(function, ast.FunctionDef) and function.decorator_list else None
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)):
            return None
        words = [arg.value for arg in call.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str)]
        if not words or len(words) != len(call.args) or call.keywords:
            return None
        return cls(call.func.value.id, call.func.attr, words[0] if len(words) > 1 else None, words[-1])

    @classmethod
    def scenario_paths_in(cls, text: str) -> set[str]:
        """The path under its sub-epic of each scenario the decorators of text, a shared story file, name: its story's
        part and its own, as a tier's lists name it (*ReplayLists*)."""
        lines = text.splitlines()
        read = [cls.read(lines[at:]) for at, line in enumerate(lines) if line.startswith("@")]
        return {f"{Name(each.story).title_slug}/{Name(each.name).title_slug}" for each in read if each is not None and each.call == "scenario"}

    def written_as(self, span: SpanAsRead, opening: str) -> List[str]:
        """span's lines with its decorator written as opening, on one line where a formatter had wrapped it."""
        through = call_through(span.lines, span.opening + 1, "#")
        return [*span.lines[:span.opening], span.opening_rendered(opening)[span.opening], *span.lines[through:]]

    def named(self, name: str, writing: Any) -> str:
        """The decorator written again naming the scenario name, under the story it names, each quoted as writing, the
        story test's writing, quotes a name."""
        words = [*([self.story] if self.story is not None else []), name]
        return f"@{self.target}.{self.call}({', '.join(writing.quoted(word) for word in words)})"


class PythonCodeLines(StoryTestLines):
    """*PythonCodeLines* is how a story, a scenario or a step of a Python story test writes its own lines when an edit
    renders it through the Python adapter (*PersistentNode* ``_span_rendered``): its span is its block
    (*StoryTestBlock*), read from the ``with`` line that opens it (*SpanAsRead*), and rendered with that line as the
    story test's writing writes it and every other line of the block as read, with a part put in, moved or the block
    taken out as the edit says (*StoryTestLines*)."""

    declared_names = PythonDeclaredNames
    # The call its block opens, as it was read; none for a block a decorated function opens.
    called: Optional["WithCall"] = None

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> "StoryTestBlock":
        """Its block in the story test at place, else where the knowledge graph places it."""
        node = self._graph_node
        return StoryTestBlock(node, texts, "python", node.practice.formats.adapter_class("python")().writing, place)


class PythonStep(PythonCodeLines, Step):
    """A step of a Python story test, written as a ``with given("...")`` block; an edit of what it says or the keyword it
    opens with writes the block's opening line again, and a removal takes the block out."""

    # The decorator a shared story file opens a step's function with, written as it was read, its keyword and words
    # written again; none for a step written as a `with given(...)` block.
    decorated: Optional["FunctionDecorator"] = None

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonStep"]:
        """The step its block opens, with the keyword and words its call, or in a shared story file its function's
        decorator, says; none when the block opens no step."""
        decorated = FunctionDecorator.read(lines)
        called = WithCall.read(lines) if decorated is None else None
        opened = (decorated.call, decorated.name) if decorated is not None else called
        if opened is None or opened[0] not in _STEP_CALLS:
            return None
        keyword, step_type = _STEP_CALLS[opened[0]]
        read = type(self)(opened[1], step_type)
        read.keyword = keyword
        read.decorated, read.called = decorated, called
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing)
        return read

    def span_render(self, read: "PythonStep") -> List[str]:
        """Its block as read, its opening line as the writing writes the step, or its decorator calling it by its
        keyword with its words."""
        span = read.span_as_read
        if read.decorated is None:
            return span.edit_rendered(read.called.written_as(span, span.writing.step_block(read, "")[0]))
        return span.edit_rendered(read.decorated.written_as(span, f"@{read.decorated.target}.{_decorated_call(read)}({span.writing.quoted(read.text)})"))

    def span_edited(self, read: "PythonStep", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: what it says, and the keyword it opens with, or its block taken out."""
        if operation == "step_said":
            read.keyword, read.text = arguments["keyword"], arguments["text"]
        elif not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


class PythonScenario(PythonCodeLines, CodeScenario):
    """A scenario of a Python story test, written as a ``with scenario("...")`` block, or in a shared story file as a
    function under ``@shared_stories.scenario("Story", "...")``; a rename writes the block's opening line, or the
    decorator, again, as does a rename of its story where the decorator names the story, its examples are written over the comment lines its block carries them on, put in first in its
    body when it carries none, a step added is
    put in after its last step and a step chained onto another just after the last step of that chain, and a removal
    takes the block out."""

    syntax = PythonSyntax()
    step_class = PythonStep

    # The decorator a shared story file opens a scenario's function with, written as it was read, its scenario's name
    # written again; none for a scenario written as a `with scenario(...)` block.
    decorated: Optional["FunctionDecorator"] = None

    def read(self, body: str, example_names: List[str] | None = None) -> None:
        shared, own = self.syntax.of_scenario(body)
        self.backgrounds = self.syntax.backgrounds_in(shared)
        super().read(own, example_names)

    def span_read(self, lines: List[str], adapter: type) -> Optional["PythonScenario"]:
        """The scenario its block opens, called as its call or, in a shared story file, its function's decorator says,
        with the examples its comment lines carry; none when the block opens no scenario."""
        decorated = FunctionDecorator.read(lines)
        called = WithCall.read(lines) if decorated is None else None
        opened = (decorated.call, decorated.name) if decorated is not None else called
        if opened is None or opened[0] != "scenario":
            return None
        read = type(self)(opened[1])
        read.decorated, read.called = decorated, called
        read.take_example_rows("\n".join(lines))
        read.span_as_read = SpanAsRead.from_lines(lines, adapter().writing, 0, EXAMPLES_SAID, range(1, len(lines)))
        return read

    def span_render(self, read: "PythonScenario") -> List[str]:
        """Its block as read, its opening line as the writing writes the scenario, or its decorator naming it, the
        comment lines its read found its examples on as the writing writes its examples, put in first in its body when
        none was found, and what the edit puts in or takes out."""
        span = read.span_as_read
        opening = read.decorated.named(read.name, span.writing) if read.decorated is not None else span.writing.scenario_block(read, "")[0]
        lines = (read.decorated or read.called).written_as(span, opening)
        return span.edit_rendered(span.marked_rendered(lines, scenario_examples_lines(read), read._body_at()))

    def story_named_in(self, lines: List[str]) -> str:
        """The story the decorator lines open with names, as a shared story file's does; empty for any other block."""
        decorated = FunctionDecorator.read(lines)
        return decorated.story or "" if decorated is not None and decorated.call == "scenario" else ""

    def scenario_named_in(self, lines: List[str]) -> str:
        """The scenario the decorator lines open with names, as a shared story file's does; empty for any other line."""
        decorated = FunctionDecorator.read(lines)
        return decorated.name if decorated is not None and decorated.call == "scenario" else ""

    def block_beside(self, lines: List[str], scenario: "Scenario", story: str, writing: Any) -> List[str]:
        """scenario, of the story called story, as the function a shared story file writes it as beside lines, its own
        block there: its decorator called on what its own is, naming story, over a function taking the
        parameter its own takes, its body as writing writes it."""
        decorated = FunctionDecorator.read(lines)
        decorated.story = story
        parameter = _parameter_of(lines[opened_through(lines, 1, "#") - 1]) or "s"
        return [decorated.named(scenario.name, writing), f"def _({parameter}):", *writing.scenario_block(scenario, "")[1:]]

    def _body_at(self) -> int:
        """The first line of its body, counted from its block's first line: the one after its decorators and its
        function's `def`, or after its `with scenario(...)` line, or lines."""
        return self.span_as_read.opened

    def _step_written(self, read: "PythonScenario", step: "Step") -> List[str]:
        """The lines step is put in as among read's steps: its block as the writing writes it, or, in a shared story
        file, a function under the decorator its scenario's function calls a step by (``@s.then("...")``), taking the
        parameter its other steps take, its body as the block's, a blank line parting it from the step above."""
        block = read.span_as_read.writing.step_block(step, "")
        if read.decorated is None:
            return block
        lines = read.span_as_read.lines
        target = _parameter_of(lines[read._body_at() - 1]) or "s"
        world = next((_parameter_of(line) for line in lines[read._body_at():] if _parameter_of(line)), "world")
        return ["", f"@{target}.{_decorated_call(step)}({read.span_as_read.writing.quoted(step.text)})", f"def _({world}):", *block[1:]]

    def span_edited(self, read: "PythonScenario", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the name of its story its decorator gives; the examples its comment
        lines carry, and whether it is an outline;
        a step put in after the part that begins at after, else after its last step (``_step_written``); its steps
        moved or taken out; or its block taken out."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "story_renamed" and read.decorated is not None:
            read.decorated.story = arguments["name"]
        elif operation == "examples_written":
            read.examples.clear()
            for name, value in arguments["examples"].items():
                read.examples[name] = value
            read.is_outline = arguments["is_outline"]
        elif operation == "step_put":
            if not read.span_as_read.part_put(self._step_written(read, arguments["step"]), arguments.get("after")):
                raise OwnLinesNotWritten(self, operation)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        elif operation == "parts_taken":
            self._parts_taken(read, arguments)
        elif not self._section_written(read, operation, arguments) and not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


def _decorated_call(step: "Step") -> str:
    """The method a shared story file's decorator calls step by: ``and_`` or ``but_`` for a continuation, else the
    keyword it opens with, such as ``then``, which an edit gives it before its type follows; its type when it has none."""
    return {"And": "and_", "But": "but_"}.get(step.keyword) or step.keyword.casefold() or step.phase


def _parameter_of(line: str) -> Optional[str]:
    """The first parameter of the function line defines, ``s`` in ``def _(s):``; none for a line that defines none."""
    defined = _DEFINED.match(line)
    return defined.group("parameter") if defined is not None else None


# A function's definition and its first parameter, as a shared story file defines a scenario's and a step's function.
_DEFINED = re.compile(r"^\s*def\s+\w+\(\s*(?P<parameter>\w+)")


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
        called = WithCall.read(lines[opening:])
        if called is None or called.call != "story":
            return None
        read = type(self)(called.words, 1)
        read.called = called
        read._read_description("\n".join(lines[:opening]))
        read.span_as_read = SpanAsRead.from_lines(lines, writing, opening, _ACTOR_SAID, range(opening))
        return read

    def span_render(self, read: "PythonStory") -> List[str]:
        """Its comment lines and block as read, its opening line and the comment line naming it as the writing writes
        them, the actor line its read found written as the writing writes it, put in just above the opening line when
        none was found, or taken out when it has no actor; and a scenario put in or its scenarios moved."""
        span = read.span_as_read
        lines = span.named_rendered(read.called.written_as(span, span.writing.story_open(read)[-1]), read.name)
        return span.edit_rendered(span.marked_rendered(lines, actor_lines(read, ""), span.opening))

    def span_edited(self, read: "PythonStory", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the actor it points from, none for an empty one; a scenario put in
        after its last scenario; or its scenarios moved."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "change_actor":
            read.actors = actors_in(arguments["actor"])
        elif operation == "scenario_put":
            read.span_as_read.part_put(read.span_as_read.writing.scenario_block(arguments["scenario"], ""), None)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        elif not self._section_written(read, operation, arguments):
            raise OwnLinesNotWritten(self, operation)


class PythonEpic(CodeEpic):
    story_class = PythonStory
