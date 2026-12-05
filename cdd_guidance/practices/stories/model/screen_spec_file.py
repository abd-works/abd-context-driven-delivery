"""ScreenSpecFile. A screen spec in TypeScript or JavaScript (``*.story.ui.spec.ts``, ``*.story.ui.spec.js``) read as
the code of its stories' scenarios.

A screen spec does what a person does on a page: each ``test.describe('Story', ...)`` is one story, and each
``test('Scenario', async ({ page }) => { ... })`` inside it one of its scenarios. A test that names its steps, each a
call such as ``await step(page, 'When the Customer pays', async () => { ... })``, has those steps, each with its keyword,
its words, and the code inside its call as its body; the code between the calls, such as the line that makes the page's
visitor, belongs to no step. A test written as code with no step words has its steps read from its statements: those
that only seed the fixture before anything happens are its Givens, those that check what the page shows
(``expect(...)``) its Thens, and the rest its Whens. Each such step's text is the first line of its first statement, and
its body the statements it is made of, so it is linked to what they call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.source_code import BracketStructure
from cdd_guidance.practices.source_code import CodeBody
from cdd_guidance.practices.stories.model.story_file import StoryFile
from cdd_guidance.practices.stories.model.story_map import StepType
from cdd_guidance.practices.stories.model.story_map_files import source_at

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Scenario, Story

# How a screen spec's name ends before its language's extension.
SCREEN_SPEC_STEM = ".story.ui.spec"
# The call and its callback up to the `{` opening the callback's body: `test('Name', async ({ page }) => {`.
_DESCRIBE = re.compile(r"\btest\.describe\(\s*(['\"`])(?P<name>.+?)\1\s*,.*?=>\s*\{", re.S)
_TEST = re.compile(r"\btest\(\s*(['\"`])(?P<name>.+?)\1\s*,.*?=>\s*\{", re.S)
_CHECK = re.compile(r"\bexpect\s*\(")
_SEED = re.compile(r"\b(?:write|seed|reset)\w*\s*\(")
_KEYWORDS = {StepType.GIVEN: "Given", StepType.WHEN: "When", StepType.THEN: "Then"}
# A step the test names: `step(page, 'When the Customer pays', async () => {`, up to the `{` opening its callback's body.
_NAMED_STEP = re.compile(r"\bstep\(\s*\w+\s*,\s*(['\"`])(?P<words>.+?)\1\s*,.*?=>\s*\{", re.S)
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
        return BracketStructure(self.text)

    def _stories(self) -> list:
        """The stories the file describes, each with a scenario for each of its tests."""
        story_class = self.model.story_class
        stories: dict[str, object] = {}
        for describe in _DESCRIBE.finditer(self.text):
            story = stories.setdefault(describe.group("name"), story_class(describe.group("name"), len(stories) + 1))
            for test in _TEST.finditer(self._brackets.braced(describe.end() - 1) or ""):
                scenario = self._scenario(story, test)
                scenario.source = self._lines_of(describe.end() + test.start())
                story.scenarios.append(scenario)
        return list(stories.values())

    def _lines_of(self, at: int):
        """Where the test call that starts at the offset at of the file is written: its line, counted from 1."""
        return source_at(self.path, self.text.count("\n", 0, at) + 1)

    def _scenario(self, story: "Story", test: re.Match) -> "Scenario":
        scenario = story.scenario_class(name=test.group("name"), sequential_order=len(story.scenarios) + 1)
        body = BracketStructure(test.string).braced(test.end() - 1) or ""
        if _NAMED_STEP.search(body):
            self._add_named_steps(scenario, body)
            return scenario
        for order, step in enumerate(self._steps_in(body), start=1):
            made = scenario.step_class(step.lines[0].strip(), step.phase, order)
            made.keyword = _KEYWORDS[step.phase]
            made.body = CodeBody("\n".join(step.lines), self.model.language)
            scenario.steps.append(made)
        return scenario

    def _add_named_steps(self, scenario: "Scenario", body: str) -> None:
        """Add a step for each step call in the test's body, in order: its keyword is the first word of its words, and an
        And or But takes the phase of the step before it."""
        phase = StepType.GIVEN
        braces = BracketStructure(body)
        for order, named in enumerate(_NAMED_STEP.finditer(body), start=1):
            keyword, _, text = self._shown(named.group("words")).strip().partition(" ")
            phase = phase if keyword.casefold() in _CONTINUING else _PHASES.get(keyword.casefold(), phase)
            made = scenario.step_class(text.strip(), phase, order)
            made.keyword = keyword
            made.body = CodeBody(braces.braced(named.end() - 1) or "", self.model.language)
            scenario.steps.append(made)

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
        return found.read_text(encoding="utf-8") if found is not None else ""

    def _steps_in(self, body: str) -> list[StepLines]:
        """The test's statements grouped into steps: each run of statements of one phase is one step. A statement starts
        on a line at the body's own indentation; deeper lines continue it."""
        lines = [line for line in body.splitlines() if line.strip() and not line.strip().startswith("//")]
        base = min((len(line) - len(line.lstrip()) for line in lines), default=0)
        steps: list[StepLines] = []
        for line in lines:
            starts = len(line) - len(line.lstrip()) == base
            phase = self._phase_of(line, acted=any(step.phase is not StepType.GIVEN for step in steps)) if starts else steps[-1].phase
            if not steps or (starts and phase is not steps[-1].phase):
                steps.append(StepLines(phase))
            steps[-1].lines.append(line)
        return steps

    def _phase_of(self, statement: str, acted: bool) -> StepType:
        """A check is a Then; a seed before anything is done is a Given; anything else is a When."""
        if _CHECK.search(statement):
            return StepType.THEN
        if not acted and _SEED.search(statement):
            return StepType.GIVEN
        return StepType.WHEN


def is_screen_spec(text: str) -> bool:
    """True for the text of a screen spec: it describes its stories with ``test.describe(...)``."""
    return bool(_DESCRIBE.search(text))
