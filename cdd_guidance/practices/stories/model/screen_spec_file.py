"""ScreenSpecFile. A screen spec in TypeScript or JavaScript (``*.story.ui.spec.ts``, ``*.story.ui.spec.js``) read as
the code of its stories' scenarios.

A screen spec does what a person does on a page: each ``test.describe('Story', ...)`` at the top of the file is one
story. Inside it, each ``test('Scenario', async ({ page }) => { ... })`` is one of its scenarios, written as code with no
step words: its steps are read from the test's statements, those that only seed the fixture before anything happens
its Givens, those that check what the page shows (``expect(...)``) its Thens, and the rest its Whens, each step's text
the first line of its first statement and its body the statements it is made of, so it is linked to what they call.
A ``test.describe('Scenario', ...)`` nested in the story's is one of its scenarios too, written a step to a test: each
``test('Then the page says so', ...)`` is one step, its keyword the test name's first word and its text the rest, as the
board's screen specs write them. A nested describe is never a story of its own, so a scenario's name never stands on
the map as a story under the sub-epic whose folder holds the spec.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cached_property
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
# The step words a test of a nested describe opens its name with, and the phase each starts.
_PHASES = {"given": StepType.GIVEN, "when": StepType.WHEN, "then": StepType.THEN}
_STEP_WORDS = {*_PHASES, "and", "but"}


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
        """The stories the file describes at its top, each with a scenario for each of its tests and each describe
        nested in it."""
        story_class = self.model.story_class
        stories: dict[str, object] = {}
        for describe, _ in self._outermost(_DESCRIBE, self.text, 0):
            story = stories.setdefault(describe.group("name"), story_class(describe.group("name"), len(stories) + 1))
            body = self._brackets.braced(describe.end() - 1) or ""
            nested = list(self._outermost(_DESCRIBE, body, describe.end()))
            calls = [(match.start(), self._described_scenario, match) for match, _ in nested]
            calls += [
                (match.start(), self._scenario, match)
                for match in _TEST.finditer(body)
                if not any(inner.end() <= match.start() < end for inner, end in nested)
            ]
            for start, read, match in sorted(calls, key=lambda call: call[0]):
                scenario = read(story, match)
                scenario.source = self._lines_of(describe.end() + start)
                story.scenarios.append(scenario)
        return list(stories.values())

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

    def _described_scenario(self, story: "Story", describe: re.Match) -> "Scenario":
        """The scenario a describe nested in story's names, a step for each of its tests: the test name's first word
        is the step's keyword, a chained And taking the one before it, and the rest its text."""
        scenario = story.scenario_class(name=describe.group("name"), sequential_order=len(story.scenarios) + 1)
        body = BracketStructure(describe.string).braced(describe.end() - 1) or ""
        phase = StepType.GIVEN
        for order, test in enumerate(_TEST.finditer(body), start=1):
            keyword, _, text = test.group("name").partition(" ")
            phase = _PHASES.get(keyword.casefold(), phase)
            made = scenario.step_class(text if keyword.casefold() in _STEP_WORDS else test.group("name"), phase, order)
            made.keyword = keyword if keyword.casefold() in _STEP_WORDS else _KEYWORDS[phase]
            made.body = CodeBody(BracketStructure(body).braced(test.end() - 1) or "", self.model.language)
            scenario.steps.append(made)
        return scenario

    def _lines_of(self, at: int):
        """Where the test call that starts at the offset at of the file is written: its line, counted from 1."""
        return source_at(self.path, self.text.count("\n", 0, at) + 1)

    def _scenario(self, story: "Story", test: re.Match) -> "Scenario":
        scenario = story.scenario_class(name=test.group("name"), sequential_order=len(story.scenarios) + 1)
        body = BracketStructure(test.string).braced(test.end() - 1) or ""
        for order, step in enumerate(self._steps_in(body), start=1):
            made = scenario.step_class(step.lines[0].strip(), step.phase, order)
            made.keyword = _KEYWORDS[step.phase]
            made.body = CodeBody("\n".join(step.lines), self.model.language)
            scenario.steps.append(made)
        return scenario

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
