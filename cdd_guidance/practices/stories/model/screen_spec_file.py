"""ScreenSpecFile. A screen spec in TypeScript or JavaScript read as the code of its stories' scenarios: a browser story
test, run by Playwright against the real server (``*.story.ui.spec.ts``, ``*.story.ui.spec.js``), or a page-tier story
test, run by vitest on the page's own components with no browser (``*.story.ui.test.tsx``, ``*.story.ui.test.ts``). A
page-tier story test writes ``describe`` for ``test.describe`` and ``it`` for ``test``, and is read the same way.

A screen spec does what a person does on a page: each ``test.describe('Story', ...)`` at the top of the file is one
story. Inside it, each ``test('Scenario', async ({ page }) => { ... })`` is one of its scenarios. A test that names its
steps, each a call such as ``await step(page, 'When the Customer pays', async () => { ... })``, or one whose callback is a
single call without braces, ``step(page, 'Then it says so', () => expect(note).toBeVisible())``, has those steps, each
with its keyword, its words, and the code inside its call as its body; the code between the calls, such as the line that
makes the page's visitor, belongs to no step. A test written as code with no step words has its steps read from its
statements: those that only seed the fixture before anything happens are its Givens, those that check what the page
shows (``expect(...)``) its Thens, and the rest its Whens. Each such step's text is the first line of its first
statement, and its body the statements it is made of, so it is linked to what they call.
A ``test.describe('Scenario', ...)`` nested in the story's is one of its scenarios too, written a step to a test: each
``test('Then the page says so', ...)`` is one step, its keyword the test name's first word and its text the rest, as the
board's screen specs write them. A nested describe is never a story of its own, so a scenario's name never stands on
the map as a story under the sub-epic whose folder holds the spec.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.source_code import BracketStructure
from cdd_guidance.practices.source_code import CodeBody
from cdd_guidance.practices.source_code.script_prose import ScriptProse
from cdd_guidance.practices.stories.model.code_story_map import unescaped
from cdd_guidance.practices.stories.model.screen_spec_spans import NAMED_CALL, STEP_CALL, ScreenSpanAsRead
from cdd_guidance.practices.stories.model.story_file import StoryFile
from cdd_guidance.practices.stories.model.story_map import StepType
from cdd_guidance.practices.stories.model.story_map_files import source_at
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from harness.graph.file_lines import text_at

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Scenario, Story

# The call and its callback up to the `{` opening the callback's body: `test('Name', async ({ page }) => {`, or, in a
# page-tier story test, `describe('Name', () => {` and `it('Name', async () => {`. A call of a member of that name on
# some other object, such as `rows.it('the first row', ...)`, is neither.
_DESCRIBE = re.compile(r"(?<![\w.$])(?:test\.)?describe\(\s*(['\"`])(?P<name>.+?)\1\s*,.*?=>\s*\{", re.S)
_TEST = re.compile(r"(?<![\w.$])(?:test|it)\(\s*(['\"`])(?P<name>.+?)\1\s*,.*?=>\s*\{", re.S)
# What says a Playwright file is a screen spec, whatever its name.
_PLAYWRIGHT_DESCRIBE = re.compile(r"\btest\.describe\(\s*(['\"`])(?P<name>.+?)\1\s*,.*?=>\s*\{", re.S)
_CHECK = re.compile(r"\bexpect\s*\(")
_SEED = re.compile(r"\b(?:write|seed|reset)\w*\s*\(")
_KEYWORDS = {StepType.GIVEN: "Given", StepType.WHEN: "When", StepType.THEN: "Then"}
# What opens the callback of a step the test names, up to the `{` of its body or to the one call it holds without braces:
# `, async () => `, after `step(page, 'When the Customer pays'`.
_CALLBACK = re.compile(r"\s*,\s*(?:async\s*)?(?:\([^()]*\)|\w+)\s*=>\s*")
# A name the test imports from a module beside it: `import { invalidCode } from './examples/choose_lines.examples'`.
_RELATIVE_IMPORT = re.compile(r"import\s*\{(?P<names>[^}]+)\}\s*from\s*['\"](?P<module>\.[^'\"]+)['\"]")
# A string a module exports under a name: `export const invalidCode = 'Invalid code. Please try again.';`.
_EXPORTED_TEXT = re.compile(r"export\s+const\s+(?P<name>\w+)\s*(?::\s*string\s*)?=\s*(?P<q>['\"])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)\s*;")
# A name a template literal's words show the value of: `${invalidCode}`; never an outline's `${row.example}`.
_NAMED_VALUE = re.compile(r"\$\{\s*(?P<name>\w+)\s*\}")
_SCRIPT_SUFFIXES = (".ts", ".js")
_PHASES = {"given": StepType.GIVEN, "when": StepType.WHEN, "then": StepType.THEN}
# A named step that goes on from the one before it, in that step's phase.
_CONTINUING = ("and", "but")
# The step words a test of a nested describe opens its name with.
_STEP_WORDS = {*_PHASES, *_CONTINUING}


@dataclass
class StepLines:
    """One step of a test: the phase its statements are in and the statements' lines."""

    phase: StepType
    lines: list[str] = field(default_factory=list)


class ScreenSpecFile(StoryFile):
    """One screen spec, read once: a story for each ``test.describe``, with a scenario for each of its tests, whose steps'
    code is written in its model's language. Its own code is not kept."""

    @cached_property
    def _read(self) -> tuple[list, None]:
        return self._stories(), None

    @cached_property
    def _brackets(self) -> BracketStructure:
        """The brackets its code writes: the `{` of `'{broken'`, a text it seeds a file with, opens no callback."""
        return BracketStructure(self._code)

    def _callback(self, opened: int) -> str:
        """The text between the brace at opened, which opens a callback, and the one that closes it."""
        close = self._brackets.closing_bracket(opened)
        return self.text[opened + 1:close] if close is not None else ""

    def _stories(self) -> list:
        """The stories the file describes at its top, each with a scenario for each of its tests and each describe
        nested in it."""
        story_class = self.model.story_class
        stories: dict[str, object] = {}
        for describe, _ in self._outermost(_DESCRIBE, self.text, 0):
            story = stories.setdefault(describe.group("name"), story_class(describe.group("name"), len(stories) + 1))
            body = self._callback(describe.end() - 1)
            nested = list(self._outermost(_DESCRIBE, body, describe.end()))
            calls = [(match.start(), self._described_scenario, match) for match, _ in nested]
            calls += [
                (match.start(), self._scenario, match)
                for match in _TEST.finditer(body)
                if not any(inner.end() <= match.start() < end for inner, end in nested)
            ]
            for start, read, match in sorted(calls, key=lambda call: call[0]):
                scenario = read(story, match, describe.end())
                scenario.source = self._lines_of(describe.end() + start)
                story.scenarios.append(scenario)
        return list(stories.values())

    def story_renamed(self, lines: set[int], name: str) -> str | None:
        """The text with each describe at its top that holds one of lines, counted from 1, called name; none when one
        writes its name in a way no edit writes."""
        text = self.text
        for describe, end in reversed(list(self._outermost(_DESCRIBE, self.text, 0))):
            first, last = (self.text.count("\n", 0, at) + 1 for at in (describe.start(), end))
            if any(first <= line <= last for line in lines):
                block = ScreenSpanAsRead.opening_in(self.text[describe.start():end].split("\n"), self.model.writing, NAMED_CALL)
                if block is None or not block.edited("rename", {"name": name}):
                    return None
                text = f"{text[:describe.start()]}{chr(10).join(block.rendered)}{text[end:]}"
        return text

    def story_parted(self, lines: set[int]) -> tuple[str, str]:
        """The story whose describe at the top holds one of lines, counted from 1, parted from the file: the text left
        once each such describe is taken out, with the comment lines just above it, and the text of a browser story test
        of the story's own, the lines above the file's first describe, its imports and hooks, then those describes. A
        file whose describes hold none of lines is left as it is, and parts nothing."""
        text, taken = self.text, []
        describes = list(self._outermost(_DESCRIBE, text, 0))
        for describe, end in reversed(describes):
            first, last = (text.count("\n", 0, at) + 1 for at in (describe.start(), end))
            if not any(first <= line <= last for line in lines):
                continue
            start, stop = _block_bounds(text, describe.start(), end)
            taken.insert(0, text[start:stop])
            blank_above = text.rfind("\n", 0, start - 1) + 1
            if start and not text[blank_above:start].strip() and not text[stop:text.find("\n", stop) + 1 or len(text)].strip():
                start = blank_above
            text = text[:start] + text[stop:]
        if not taken:
            return self.text, ""
        return text, self.header + ("\r\n" if "\r\n" in self.text else "\n").join(taken)

    @property
    def header(self) -> str:
        """The lines above the file's first describe, its comments, imports, constants and hooks, the comment lines just
        above that describe left out: what a browser story test of a story's own made from this one starts with. The
        whole text when it holds no describe."""
        describes = list(self._outermost(_DESCRIBE, self.text, 0))
        if not describes:
            return self.text
        return self.text[:_block_bounds(self.text, describes[0][0].start(), describes[0][1])[0]]

    def _outermost(self, pattern: re.Pattern, text: str, offset: int):
        """Each call of pattern in text that no earlier one of them holds in its callback, with where in text its callback
        closes; text starts at offset of the file."""
        end = -1
        for match in pattern.finditer(text):
            if match.start() < end:
                continue
            close = self._brackets.closing_bracket(offset + match.end() - 1)
            end = (close - offset) if close is not None else len(text)
            yield match, end

    def _described_scenario(self, story: "Story", describe: re.Match, offset: int) -> "Scenario":
        """The scenario a describe nested in story's names, its text starting at offset of the file, a step for each of
        its tests: the test name's first word is the step's keyword, a chained And taking the one before it, and the
        rest its text."""
        scenario = story.scenario_class(name=describe.group("name"), sequential_order=len(story.scenarios) + 1)
        body = self._callback(offset + describe.end() - 1)
        phase = StepType.GIVEN
        for order, test in enumerate(_TEST.finditer(body), start=1):
            keyword, _, text = test.group("name").partition(" ")
            phase = _PHASES.get(keyword.casefold(), phase)
            made = scenario.step_class(text if keyword.casefold() in _STEP_WORDS else test.group("name"), phase, order)
            made.keyword = keyword if keyword.casefold() in _STEP_WORDS else _KEYWORDS[phase]
            made.body = CodeBody(self._callback(offset + describe.end() + test.end() - 1), self.model.language)
            if keyword.casefold() in _STEP_WORDS:
                made.source = self._lines_of(offset + describe.end() + test.start())
            scenario.steps.append(made)
        return scenario

    def _lines_of(self, at: int):
        """Where the call of a test or a step that starts at the offset at of the file is written: its line, counted
        from 1."""
        return source_at(self.path, self.text.count("\n", 0, at) + 1)

    def _scenario(self, story: "Story", test: re.Match, offset: int) -> "Scenario":
        """The scenario test, a call in a text that starts at offset of the file, names, with its steps."""
        scenario = story.scenario_class(name=test.group("name"), sequential_order=len(story.scenarios) + 1)
        body = self._callback(offset + test.end() - 1)
        named = self._named_steps(body, offset + test.end())
        if named:
            self._add_named_steps(scenario, named, offset + test.end())
            return scenario
        for order, step in enumerate(self._steps_in(body), start=1):
            made = scenario.step_class(step.lines[0].strip(), step.phase, order)
            made.keyword = _KEYWORDS[step.phase]
            made.body = CodeBody("\n".join(step.lines), self.model.language)
            scenario.steps.append(made)
        return scenario

    @cached_property
    def _code(self) -> str:
        """The file's text with what is no code in it blanked, every place kept."""
        return ScriptProse(self.text).blanked

    def _named_steps(self, body: str, offset: int) -> list[re.Match]:
        """Each step call in the test's body, which starts at offset of the file; one a comment shows is none."""
        return [named for named in STEP_CALL.finditer(body) if self._code[offset + named.start()] == body[named.start()]]

    def _add_named_steps(self, scenario: "Scenario", steps: list[re.Match], offset: int) -> None:
        """Add a step for each of steps, the step calls of the test's body, which starts at offset of the file, in order:
        its keyword is the first word of its words, and an And or But takes the phase of the step before it."""
        phase = StepType.GIVEN
        for order, named in enumerate(steps, start=1):
            keyword, _, text = unescaped(self._shown(named.group("words"))).strip().partition(" ")
            phase = phase if keyword.casefold() in _CONTINUING else _PHASES.get(keyword.casefold(), phase)
            made = scenario.step_class(text.strip(), phase, order)
            made.keyword = keyword
            made.body = CodeBody(self._callback_held(offset + named.start(), offset + named.end()), self.model.language)
            made.source = self._lines_of(offset + named.start())
            scenario.steps.append(made)

    def _callback_held(self, start: int, words_end: int) -> str:
        """The code the callback of a step call holds, between its braces or the one call it is without them; the call
        starts at start of the file and its words end at words_end. A callback given by its name is that name."""
        close = self._brackets.closing_bracket(self._code.index("(", start), "(", ")")
        callback = _CALLBACK.match(self.text, words_end)
        held = callback.end() if callback is not None else words_end
        if self._code[held:held + 1] == "{":
            return self._callback(held)
        return self.text[held:close].strip(" ,\r\n\t")

    def _shown(self, words: str) -> str:
        """A step's words as the page shows them: each ``${name}`` naming a string the test imports from a module
        beside it, such as a message its examples module exports, read as that string. An outline's ``${row.example}``,
        and a name no such module exports as a string, stay as written."""
        texts = self._imported_texts
        return _NAMED_VALUE.sub(lambda shown: texts.get(shown.group("name"), shown.group(0)), words)

    @cached_property
    def _imported_texts(self) -> dict[str, str]:
        """Each string the test imports by name from a module beside it, by that name; none for a module not there."""
        texts: dict[str, str] = {}
        for imported in _RELATIVE_IMPORT.finditer(self.text):
            names = {part.strip().split(" as ")[-1].strip() for part in imported.group("names").split(",")}
            exported = {found.group("name"): found.group("text") for found in _EXPORTED_TEXT.finditer(self._module_text(imported.group("module")))}
            texts.update({name: text for name, text in exported.items() if name in names})
        return texts

    def _module_text(self, module: str) -> str:
        """The text of the module the test imports as module, found beside the test; empty when it is not there."""
        test = Path(self.path) if Path(self.path).is_absolute() or self.project is None else Path(self.project) / self.path
        base = test.parent / module
        found = next((path for path in (base, *(base.with_name(base.name + suffix) for suffix in _SCRIPT_SUFFIXES)) if path.is_file()), None)
        return text_at(found) if found is not None else ""

    def _steps_in(self, body: str) -> list[StepLines]:
        """The test's statements grouped into steps: each run of statements of one phase is one step. A statement starts
        on a line at the body's own indentation; deeper lines continue it."""
        lines = [line for line in body.splitlines() if line.strip() and not line.strip().startswith("//")]
        base = min((len(line) - len(line.lstrip()) for line in lines), default=0)
        steps: list[StepLines] = []
        for line in lines:
            phase = self._phase_opened(line, base, steps)
            if phase is not None:
                steps.append(StepLines(phase))
            steps[-1].lines.append(line)
        return steps

    def _phase_opened(self, line: str, base: int, steps: list[StepLines]) -> StepType | None:
        """The phase of the step line opens, after the steps before it; none when it continues the last of them, as a
        line deeper than the body's indentation base does, or a statement of the last step's phase. The test's first line opens
        one however deep it is."""
        if steps and len(line) - len(line.lstrip()) != base:
            return None
        phase = self._phase_of(line, acted=any(step.phase is not StepType.GIVEN for step in steps))
        return phase if not steps or phase is not steps[-1].phase else None

    def _phase_of(self, statement: str, acted: bool) -> StepType:
        """A check is a Then; a seed before anything is done is a Given; anything else is a When."""
        if _CHECK.search(statement):
            return StepType.THEN
        if not acted and _SEED.search(statement):
            return StepType.GIVEN
        return StepType.WHEN

    def scenario_moved_under(self, line: int, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with the describe or test of the scenario that opens on line, counted from 1, in a describe at the
        file's top, moved with the comment lines above it into the describe of story, the one that opens on, or holds a
        scenario that opens on, a line of story_lines, the lines the knowledge graph holds the story and its scenarios
        at in this file, line aside: just before the
        scenario that opens on before_line, else after its last; into a describe of story's own, called story and made
        just after the old story's, where none of them opens one. Refused (*StoryTestLeft*) when no scenario opens on
        line, since the move would otherwise be answered as made."""
        text, describes = self.text, list(self._outermost(_DESCRIBE, self.text, 0))
        old, (_, opened, closed) = self._scenario_held(line, story)
        start, stop = _block_bounds(text, opened, closed)
        block = text[start:stop]
        taken = self._taken_with_blank(start, stop)
        into = self._describe_holding(describes, [each for each in story_lines if each != line])
        if into is None:
            quote = old.group(1)
            at = _block_bounds(text, old.start(), self._brackets.closing_bracket(old.end() - 1))[1]
            put = f"\ntest.describe({quote}{story.replace(quote, chr(92) + quote)}{quote}, () => {{\n{block}}})\n"
        else:
            at, put = self._place_in(into, block, before_line)
        # The later of the two changes first, so the place of the other stays where it was read.
        if at >= taken[1]:
            text = text[:at] + put + text[at:]
        text = text[:taken[0]] + text[taken[1]:]
        return text if at >= taken[1] else text[:at] + put + text[at:]

    def scenario_taken_out(self, line: int) -> tuple[str, str]:
        """The text without the describe or test of the scenario that opens on line, counted from 1, in a describe at the
        file's top, with the comment lines above it and the blank line that parted it from the rest, and that block: the
        scenario moved under a story of another sub-epic, whose browser story test is another file
        (``scenario_put_in``). Refused (*StoryTestLeft*) when no scenario opens on line."""
        _, (_, opened, closed) = self._scenario_held(line, "a story of another sub-epic")
        start, stop = _block_bounds(self.text, opened, closed)
        taken = self._taken_with_blank(start, stop)
        return self.text[:taken[0]] + self.text[taken[1]:], self.text[start:stop]

    def scenario_put_in(self, block: str, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with block, a scenario's describe or test taken out of another browser story test
        (``scenario_taken_out``), put in the describe of story, the one that opens on, or holds a scenario that opens
        on, a line of story_lines: just before its scenario that opens on before_line, else after its last. Where none
        does, block is put in a describe of story's own, made after the rest of the text."""
        into = self._describe_holding(list(self._outermost(_DESCRIBE, self.text, 0)), story_lines)
        if into is not None:
            at, put = self._place_in(into, block, before_line)
            return self.text[:at] + put + self.text[at:]
        above = f"{self.text.rstrip()}\n\n" if self.text.strip() else ""
        return f"{above}test.describe('{story.replace(chr(39), chr(92) + chr(39))}', () => {{\n{block}}});\n"

    def _scenario_held(self, line: int, story: str) -> tuple[re.Match, tuple[str, int, int]]:
        """The describe at the file's top, and the call in it, of the scenario that opens on line, counted from 1.
        Refused (*StoryTestLeft*) when no scenario opens on line, since its move under story would otherwise be answered
        as made."""
        describes = list(self._outermost(_DESCRIBE, self.text, 0))
        held = [(describe, call) for describe, _ in describes for call in self._scenario_calls(describe) if self._line_at(call[1]) == line]
        if not held:
            raise StoryTestLeft(f"opens no scenario of a story's describe, so the scenario moved under {story} is not moved here: move it by hand, then call graph.synch", line, "".join(self.text.splitlines(keepends=True)[line - 1:line]).strip(), self.path)
        return held[0]

    def _describe_holding(self, describes: list[tuple[re.Match, int]], lines: list[int]) -> re.Match | None:
        """The describe at the file's top that opens on one of lines, or holds a scenario that does; none when no
        describe does."""
        return next((describe for describe, _ in describes if self._line_at(describe.start()) in lines or any(self._line_at(call[1]) in lines for call in self._scenario_calls(describe))), None)

    def _scenario_calls(self, describe: re.Match) -> list[tuple[str, int, int]]:
        """Each describe and test inside describe, one at the file's top, that is a scenario: its name, where its call
        starts in the file and where its callback closes."""
        body, offset = self._callback(describe.end() - 1), describe.end()
        nested = [(match, end) for match, end in self._outermost(_DESCRIBE, body, offset)]
        tests = [(match, None) for match in _TEST.finditer(body) if not any(inner.start() <= match.start() < end for inner, end in nested)]
        calls = [(match.group("name"), offset + match.start(), self._brackets.closing_bracket(offset + match.end() - 1)) for match, _ in nested + tests]
        return sorted(calls, key=lambda call: call[1])

    def _line_at(self, offset: int) -> int:
        return self.text.count("\n", 0, offset) + 1

    def _taken_with_blank(self, start: int, stop: int) -> tuple[int, int]:
        """The text from start to stop, a scenario's block, with the blank line that parts it from the one above when it
        is the last of its story, else the one below."""
        text = self.text
        below = text[stop:text.find("\n", stop) + 1 or len(text)]
        above = text.rfind("\n", 0, max(start - 1, 0)) + 1
        if not below.strip() and below:
            return start, stop + len(below)
        if start and not text[above:start].strip() and below.strip().startswith("}"):
            return above, stop
        return start, stop

    def _place_in(self, describe: re.Match, block: str, before_line: int | None) -> tuple[int, str]:
        """Where in the file block goes inside describe, and what is put there: just before its scenario that opens on
        before_line, a blank line after it, else after its last scenario, a blank line before it, else just inside its
        closing line."""
        calls = self._scenario_calls(describe)
        following = next((call for call in calls if before_line is not None and self._line_at(call[1]) == before_line), None)
        if following is not None:
            return _block_bounds(self.text, following[1], following[2])[0], f"{block}\n"
        if calls:
            return _block_bounds(self.text, calls[-1][1], calls[-1][2])[1], f"\n{block}"
        return self.text.rfind("\n", 0, self._brackets.closing_bracket(describe.end() - 1)) + 1, block


def _block_bounds(text: str, opened: int, closed: int) -> tuple[int, int]:
    """Where the describe opened at opened and closed at closed stands in text: from the start of its line, the
    comment lines just above it among it, to the end of the line it closes on."""
    start = text.rfind("\n", 0, opened) + 1
    while start > 0:
        above = text.rfind("\n", 0, start - 1) + 1
        if not text[above:start].lstrip().startswith(("//", "/*", "*")):
            break
        start = above
    stop = text.find("\n", closed)
    return start, len(text) if stop < 0 else stop + 1


def is_screen_spec(text: str) -> bool:
    """True for the text of a browser story test, whatever its name: it describes its stories with
    ``test.describe(...)``. A page-tier story test is told by its name (*is_screen_spec_file*)."""
    return bool(_PLAYWRIGHT_DESCRIBE.search(text))
