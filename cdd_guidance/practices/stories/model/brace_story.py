"""Story files in the brace languages: TypeScript and JavaScript read and spell stories the same way."""
from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.source_code import CodeLanguage
from cdd_guidance.practices.stories.model.brace_spans import BraceCodeLines, BraceSpanAsRead, call_opened
from cdd_guidance.practices.stories.model.brace_story_file import BraceStoryFile
from cdd_guidance.practices.stories.model.code_story_map import CodeScenario, CodeStory, CodeStoryMap, StorySyntax, unescaped
from cdd_guidance.practices.stories.model.screen_spec_spans import NAMED_CALL, STEP_CALL, ScreenSpanAsRead
from cdd_guidance.practices.stories.model.story_file import StoryFile
from cdd_guidance.practices.stories.model.story_map import Background, Step, StepType, Story, actors_in
from cdd_guidance.practices.stories.model.story_test_blocks import BraceBlockWithComments
from cdd_guidance.practices.stories.model.story_test_library import StoryTestLibrary
from cdd_guidance.practices.stories.model.story_test_spans import EXAMPLES_SAID
from cdd_guidance.practices.stories.model.story_writing import StepClause, StoryFilePlace, StoryWriting, actor_lines, background_examples_line, example_names_of, scenario_examples_lines, story_description, story_notes_lines


class BraceSyntax(StorySyntax):
    """How a brace-language story file writes stories: `story(...)`, `scenario(...)` and `background(...)` calls whose
    callbacks hold `given(...)` step calls. TypeScript and JavaScript read them the same way."""

    # A step call: its verb, chained (`.and`, `.but`) or not, and the words it is called with.
    step_call = re.compile(
        r"(?P<kw>\.(?:and|but)|(?<![.\w])(?:given|when|then|but))\(\s*(?P<q>['\"`])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)",
        re.IGNORECASE,
    )
    scenario_pattern = re.compile(r"scenario\(\s*(?P<q>['\"`])(?P<name>(?:\\.|(?!(?P=q)).)*)(?P=q)")
    _BACKGROUND = re.compile(r"background\(\s*(?:(?P<q>['\"])(?P<scope>\w+)(?P=q)\s*,\s*)?")
    import_pattern = re.compile(
        r"import\s*\{(?P<names>[^}]+)\}\s*from\s*['\"][^'\"]*examples[^'\"]*['\"]"
    )
    story_start = re.compile(r"(?=/\*\*\s*\n \* Story:)")
    story_mark = re.compile(r"\*\s*Story:")
    story_name_pattern = re.compile(r"\*\s*Story:\s*(?P<name>.+)")
    # A story call and the name it is made with.
    story_call = re.compile(r"(?i)(?:shareStory|story)\(\s*(?P<q>['\"])(?P<name>(?:\\.|(?!(?P=q)).)*)(?P=q)")

    def without_background(self, body: str) -> str:
        """The body with every background call and its callback taken out."""
        while True:
            match = self._BACKGROUND.search(body)
            if match is None:
                return body
            arrow = body.find("=>", match.end())
            brace = body.find("{", arrow if arrow >= 0 else match.end())
            if brace < 0:
                return body[:match.start()] + body[match.end():]
            inner = self._balanced(body, brace)
            body = body[:match.start()] + body[brace + len(inner) + 2:]

    def scenario_blocks(self, content: str) -> List[tuple]:
        blocks = []
        for match in self.scenario_pattern.finditer(content):
            arrow = content.find("=>", match.end())
            brace = content.find("{", arrow if arrow >= 0 else match.end())
            body = self._balanced(content, brace) if brace >= 0 else ""
            blocks.append((match.group("name"), body))
        return blocks

    def backgrounds_in(self, content: str) -> List[Background]:
        found: List[Background] = []
        for match in self._BACKGROUND.finditer(content):
            body = self._background_body(content, match)
            steps = self.steps_in(body) if body is not None else []
            if body is None or (not steps and not match.group("scope")):
                continue
            background = Background(match.group("scope") or "background", len(found) + 1)
            background.steps = [step for step in steps if step.keyword == "Given"]
            background.body = body
            found.append(background)
        return found

    def _background_body(self, content: str, match: re.Match) -> Optional[str]:
        """The code of the background call match opens, outside any scenario in it; None for a call inside a scenario
        or one with no callback."""
        if self._inside_scenario(content, match.start()):
            return None
        arrow = content.find("=>", match.end())
        brace = content.find("{", arrow if arrow >= 0 else match.end())
        return self._outside_scenarios(self._balanced(content, brace)) if brace >= 0 else None

    def _calls_in(self, body: str) -> List[tuple]:
        return [(match.group("kw").lstrip("."), unescaped(match.group("text"))) for match in self.step_call.finditer(body)]

    def _name_in(self, content: str) -> Optional[str]:
        """The name the story's comment gives, else the name its story call is made with."""
        call = self.story_call.search(content)
        return super()._name_in(content) or (call.group("name") if call else None)

    def _inside_scenario(self, content: str, pos: int) -> bool:
        for match in self.scenario_pattern.finditer(content):
            if match.start() >= pos:
                break
            brace = content.find("{", content.find("=>", match.end()))
            if brace < 0:
                continue
            inner = self._balanced(content, brace)
            if brace <= pos <= brace + len(inner):
                return True
        return False


# How the brace languages write stories, which the span of a node of a story test reads its call by.
_SYNTAX = BraceSyntax()
# The step a brace-language step call opens, by the call's verb.
_STEP_CALLS = {"given": ("Given", StepType.GIVEN), "when": ("When", StepType.WHEN), "then": ("Then", StepType.THEN), "but": ("But", StepType.THEN), ".and": ("And", StepType.THEN), ".but": ("But", StepType.THEN)}
# The step a browser story test's call opens, by the first of its words.
_STEPS_ON_SCREEN = {"given": StepType.GIVEN, "when": StepType.WHEN, "then": StepType.THEN, "and": StepType.THEN, "but": StepType.THEN}
# A line of a story's doc comment that names the actor the story points from, and what comes before the name.
_ACTOR_SAID = re.compile(r"^(?P<lead>\s*\*\s*)Actor:\s")


class BraceStep(BraceCodeLines, Step):
    """A step of a story test in a brace language, written as a call such as `given("...", () => {`, or chained onto the
    step before it (`.and("...", () => {`); an edit of what it says, or of its keyword within its kind of call, writes
    the call's words again, and a removal takes the statement out, or its chained call out of the chain."""

    def span_read(self, lines: List[str], adapter: type) -> Optional["BraceStep"]:
        """The step its call opens, with the keyword and words it is called with; none when the span opens no step."""
        writing = adapter().writing
        opening = 1 if len(lines) > 1 and lines[1].strip().startswith(".") else 0
        found = call_opened(_SYNTAX.step_call, lines[opening:]) if lines else None
        if found is None or found.group("kw").lower() not in _STEP_CALLS:
            return self._read_on_screen(lines, writing)
        keyword, step_type = _STEP_CALLS[found.group("kw").lower()]
        read = type(self)(unescaped(found.group("text")), step_type)
        read.keyword = keyword
        read.span_as_read = BraceSpanAsRead.from_lines(lines, writing, opening)
        return read

    def _read_on_screen(self, lines: List[str], writing: Any) -> Optional["BraceStep"]:
        """The step a browser story test's call opens, its words beginning with its keyword; none for any other."""
        span = ScreenSpanAsRead.opening_in(lines, writing, STEP_CALL, NAMED_CALL)
        keyword, _, text = span.words.strip().partition(" ") if span is not None else ("", "", "")
        if keyword.lower() not in _STEPS_ON_SCREEN:
            return None
        read = type(self)(text.strip(), _STEPS_ON_SCREEN[keyword.lower()])
        read.keyword, read.span_as_read = keyword, span
        return read

    def span_render(self, read: "BraceStep") -> List[str]:
        """Its span as read, its call's words as the writing writes the step."""
        span = read.span_as_read
        if isinstance(span, ScreenSpanAsRead):
            return span.rendered
        return span.edit_rendered(span.call_rendered(_SYNTAX.step_call, span.writing.step_block(read, "")[0]))

    def span_edited(self, read: "BraceStep", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: what it says and its keyword, which must keep it chained or not as it was; or
        its statement taken out, or its chained call out of the chain."""
        if isinstance(read.span_as_read, ScreenSpanAsRead):
            return self._edited_on_screen(read, operation, arguments)
        chained = read.continuation
        if operation == "step_said":
            read.keyword, read.text = arguments["keyword"], arguments["text"]
            if read.continuation != chained:
                raise OwnLinesNotWritten(self, operation)
        elif operation == "remove" and chained:
            read.span_as_read.unchained = (read.span_as_read.opening, len(read.span_as_read.lines) - 1)
        elif not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


class BraceScenario(BraceCodeLines, CodeScenario):
    """A scenario read from a brace-language story file: TypeScript and JavaScript read it the same way. In a story
    test, a rename writes its call's name again, its examples are written over the comment lines its callback carries
    them on, put in first in it when it carries none, a step added is put in after its last step, a step chained onto
    another is chained onto the statement that holds that one, its steps move among themselves, and a removal takes the
    block out (*BraceCodeLines*)."""

    syntax = _SYNTAX
    step_class = BraceStep

    def read(self, body: str, example_names: List[str] | None = None) -> None:
        self.backgrounds = self.syntax.backgrounds_in(body)
        super().read(self.syntax.without_background(body), example_names)

    def span_read(self, lines: List[str], adapter: type) -> Optional["BraceScenario"]:
        """The scenario its call opens, called as its call says, with the examples its comment lines carry; none when
        the span opens no scenario."""
        writing = adapter().writing
        found = call_opened(_SYNTAX.scenario_pattern, lines) if lines else None
        if found is None:
            return self._read_on_screen(lines, writing)
        read = type(self)(unescaped(found.group("name")))
        read.take_example_rows("\n".join(lines))
        read.span_as_read = BraceSpanAsRead.from_lines(lines, writing, 0, EXAMPLES_SAID, range(1, len(lines)))
        return read

    def _read_on_screen(self, lines: List[str], writing: Any) -> Optional["BraceScenario"]:
        """The scenario a browser story test's call opens; none for any other."""
        span = ScreenSpanAsRead.opening_in(lines, writing, NAMED_CALL)
        if span is None:
            return None
        read = type(self)(span.words)
        read.span_as_read = span
        return read

    def span_render(self, read: "BraceScenario") -> List[str]:
        """Its block as read, its call's name as the writing writes the scenario, the comment lines its read found its
        examples on as the writing writes its examples, put in first in its callback when none was found, and what the
        edit puts in, moves or takes out."""
        span = read.span_as_read
        if isinstance(span, ScreenSpanAsRead):
            return span.rendered
        lines = span.call_rendered(_SYNTAX.scenario_pattern, span.writing.scenario_block(read, "")[0])
        return span.edit_rendered(span.marked_rendered(lines, scenario_examples_lines(read), span.opened))

    def span_edited(self, read: "BraceScenario", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the examples its comment lines carry, and whether it is an outline;
        a step put in after the part that holds after, else after its last step, or chained onto the statement that
        holds after; its parts moved; or its block taken out."""
        span = read.span_as_read
        if isinstance(span, ScreenSpanAsRead):
            return self._edited_on_screen(read, operation, arguments)
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "examples_written":
            read.examples.clear()
            for name, value in arguments["examples"].items():
                read.examples[name] = value
            read.is_outline = arguments["is_outline"]
        elif operation == "step_put":
            step = arguments["step"]
            block = span.writing.step_block(step, "")
            if not (span.chain_put(block, arguments["after"]) if step.continuation else span.part_put(block, arguments.get("after"))):
                raise OwnLinesNotWritten(self, operation)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        elif operation == "parts_taken":
            self._parts_taken(read, arguments)
        elif not self._section_written(read, operation, arguments) and not self._taken_out(read, operation):
            raise OwnLinesNotWritten(self, operation)


class BraceStory(BraceCodeLines, CodeStory):
    """A story read from a brace-language story file: TypeScript and JavaScript read it the same way. In a story test,
    with the doc comment above its call, a rename writes its call and the comment's story line again, an edit of its
    actor the comment's actor line, a scenario added
    is put in after its last scenario, and its scenarios move among themselves (*BraceCodeLines*)."""

    scenario_class = BraceScenario
    syntax = BraceScenario.syntax
    block_class = BraceBlockWithComments

    def span_read(self, lines: List[str], adapter: type) -> Optional["BraceStory"]:
        """The story its call opens, below the doc comment that describes it, with the actor it names and the line that
        names it; none when no line opens a story."""
        writing = adapter().writing
        opening = next((at for at in range(len(lines)) if call_opened(_SYNTAX.story_call, lines[at:])), None)
        if opening is None:
            return None
        read = type(self)(unescaped(call_opened(_SYNTAX.story_call, lines[opening:]).group("name")), 1)
        read._read_description("\n".join(lines[:opening]))
        read.span_as_read = BraceSpanAsRead.from_lines(lines, writing, opening)
        read.span_as_read.marked = [at for at in range(opening) if _ACTOR_SAID.match(lines[at])]
        return read

    def span_render(self, read: "BraceStory") -> List[str]:
        """Its doc comment and block as read, its call's name and the comment's story line naming it as the writing
        writes them, the actor line written as the writing writes it, put in just above the comment's last line when it
        names none, or taken out when the story has no actor; and a scenario put in or the scenarios moved."""
        span = read.span_as_read
        lines = span.named_rendered(span.call_rendered(_SYNTAX.story_call, span.writing.story_open(read)[-1]), read.name)
        return span.edit_rendered(self._actor_rendered(read, span, lines))

    def _actor_rendered(self, read: "BraceStory", span: BraceSpanAsRead, lines: List[str]) -> List[str]:
        """lines, span's lines written again, the actor line of its doc comment written for read's actor."""
        if span.marked:
            at = span.marked[0]
            return [*lines[:at], *actor_lines(read, _ACTOR_SAID.match(lines[at]).group("lead")), *lines[at + 1:]]
        closing = next((at for at in range(span.opening - 1, -1, -1) if lines[at].strip().endswith("*/")), None)
        if closing is None:
            return lines
        return [*lines[:closing], *actor_lines(read, f"{lines[closing][:lines[closing].index('*/')]}* "), *lines[closing:]]

    def span_edited(self, read: "BraceStory", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name; the actor it points from, none for an empty one, which a story with
        no doc comment has no line for; a scenario put in after its last scenario; or its scenarios moved."""
        span = read.span_as_read
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "change_actor":
            read.actors = actors_in(arguments["actor"])
            if not span.marked and read.actors and not any(line.strip().endswith("*/") for line in span.lines[:span.opening]):
                raise OwnLinesNotWritten(self, operation)
        elif operation == "scenario_put":
            span.part_put(span.writing.scenario_block(arguments["scenario"], ""), None)
        elif operation == "parts_moved":
            self._parts_moved(read, arguments)
        elif not self._section_written(read, operation, arguments):
            raise OwnLinesNotWritten(self, operation)


class BraceStoryWriting(StoryWriting):
    """How TypeScript and JavaScript write stories: `story(...)`, `scenario(...)`, and `given(...)` calls whose
    callbacks hold the code, a step repeating its phase chained onto the one before it. The two differ only in the line
    that imports the story-test helpers (`story_test_import`)."""

    statement_end = ";"
    story_closing = ["});"]
    no_scenarios = ["  // TODO: add main-flow scenario"]
    scenario_opening = "{indent}scenario({name}, ({{ given, when, then }}) => {{"
    scenario_closing = "{indent}}});"
    step_opening = "{indent}{verb}({text}, {callback}"
    step_closing = "{indent}}})"
    and_opening = "{indent}  {verb}({text}, {callback}"
    and_closing = "{indent}  }})"
    and_verbs = (".and", ".but")
    and_body_depth = 2
    chains_repeated_phase = True

    def __init__(self, language: CodeLanguage, helpers: str) -> None:
        """helpers is the step library a story file imports, named from the workspace root without its extension;
        library_import is how a story file of a project that holds its own is to import that one, once known."""
        super().__init__(language)
        self.placeholder = language.unfinished
        self.helpers = helpers
        self.library_import = ""

    def import_library_of(self, project: Path, folder: str) -> None:
        self.library_import = StoryTestLibrary(project, Path(self.file_name_template).suffix).imported_from(folder)

    def file_header(self, place: StoryFilePlace) -> List[str]:
        names = example_names_of(place.stories)
        examples = posixpath.relpath(place.examples_folder, place.folder)
        example_import = [f"import {{ {', '.join(names)} }} from \"{examples}\"{self.statement_end}"] if names else []
        return ["/**", f" * Epic: {place.epic.name}", f" * Orders: {place.orders}", " */", "", self.story_test_import(place.folder), *example_import, ""]

    def story_test_import(self, parent: str) -> str:
        """The line that imports the story-test helpers into a story file written in the folder parent."""
        raise NotImplementedError(f"{type(self).__name__} must import its story-test helpers")

    def story_open(self, story: "Story") -> List[str]:
        lines = ["/**", f" * Story: {story.name}", *story_description(story, " * "), *story_notes_lines(story, " * "), " */", ""]
        return lines + background_examples_line(story, "// ") + [f"story({self.quoted(story.name)}, () => {{"]

    def story_background_lines(self, background: "Background") -> List[str]:
        return self._background_lines(background, self.language.indent, "each")

    def scenario_background_lines(self, background: "Background", indent: str) -> List[str]:
        return self._background_lines(background, indent, "background")

    def _background_lines(self, background: "Background", indent: str, unnamed: str) -> List[str]:
        """background as a call, its scope unnamed when its name is none a story test can give, each given a statement of
        its own with the steps that go on from it chained onto it."""
        scope = background.name if re.fullmatch(r"\w+", background.name or "") else unnamed
        lines = [f"{indent}background({self.quoted(scope)}, ({{ given }}) => {{"]
        for step in background.steps:
            lines.extend(self._step_lines(StepClause(step, "given"), indent + self.language.indent))
        return lines + [f"{indent}}}){self.statement_end}"]


class BraceStoryMap(CodeStoryMap):
    """A story tree in a brace language, whose story files BraceStoryFile reads."""

    writing_class = BraceStoryWriting

    def story_file(self, path: str, content: str, project: Optional[Path] = None) -> StoryFile:
        """The story file at path, read block by block."""
        return BraceStoryFile(self, path, content, project if project is not None else self.project)
