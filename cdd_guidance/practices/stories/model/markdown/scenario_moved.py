"""ScenarioMoved. A scenario's section of a scenarios file, with every line a person wrote under its heading, taken out of
the story that holds it and put in another: last, or before one of that story's scenarios, in the same file or another."""

from __future__ import annotations

import re
from typing import Callable

from cdd_guidance.practices.stories.model.markdown.scenario_file import examples_end, heading_of
from cdd_guidance.practices.stories.model.story_section_moved import Heading, headings_in, shifted

_BEHAVIORS = re.compile(r"^Behaviors$", re.IGNORECASE)
_RULE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")


class ScenarioMoved:
    """*ScenarioMoved* is the section of the scenario headed on line at of text, a scenarios file, counted from 1: its
    heading, its steps, its examples and what else is written under it, to the next heading of its level or above."""

    def __init__(self, text: str, at: int) -> None:
        self._lines = text.splitlines(keepends=True)
        self._headings = headings_in(self._lines)
        self._at = at - 1
        self._end = self._section_end(self._at)
        self._break = "\r\n" if text.partition("\n")[0].endswith("\r") else "\n"

    @property
    def section(self) -> str:
        """The scenario's lines as they are written, the blank lines after them left out."""
        return "".join(self._lines[self._at:self._end]).rstrip("\r\n") + self._break

    @property
    def left(self) -> str:
        """The file without the scenario, the sections around it parted as they were."""
        first, last = self._at, self._end
        while last < len(self._lines) and not self._lines[last].strip():
            last += 1
        if last == len(self._lines):
            while first and not self._lines[first - 1].strip():
                first -= 1
        return "".join([*self._lines[:first], *self._lines[last:]])

    def line_left_of(self, line: int) -> int:
        """Where the line of another heading of the file is once the scenario left it."""
        return line if line <= self._at else line - (len(self._lines) - len(self.left.splitlines()))

    def put_before(self, text: str, other: int, named: Callable[[str], str]) -> str:
        """text, a scenarios file, with the scenario put in just before the one headed on line other, its links as named
        writes them there."""
        held = ScenarioMoved(text, other)
        return held._with(held._at, [*self._at_level(held._level_at(held._at), named), held._break])

    def put_last_in(self, text: str, story: int, named: Callable[[str], str]) -> str:
        """text, a scenarios file, with the scenario put in after the last scenario of the story headed on line story,
        or, where that story has none, at the end of its section, under a Behaviors heading where the scenario stood
        under one, its links as named writes them there."""
        held = ScenarioMoved(text, story)
        under = [heading for heading in held._headings if held._at < heading.at < held._end]
        scenarios = [heading for heading in under if heading_of(held._lines[heading.at])[0] == "scenario"]
        if scenarios:
            return held._with(held._section_end(scenarios[-1].at), [held._break, *self._at_level(scenarios[-1].level, named)])
        level = held._level_at(held._at)
        behaviors = next((heading for heading in under if _BEHAVIORS.match(heading.words)), None)
        if behaviors is not None:
            return held._with(held._section_end(behaviors.at), [held._break, *self._at_level(behaviors.level + 1, named)])
        if self._level_at(self._at) - self._story_level <= 1:
            return held._with(held._end, [held._break, *self._at_level(level + 1, named)])
        behaviors_heading = f"{'#' * (level + 1)} Behaviors{held._break}"
        return held._with(held._end, [held._break, behaviors_heading, held._break, *self._at_level(level + 2, named)])

    def put_over(self, text: str, scenario: int, named: Callable[[str], str]) -> str:
        """text with the scenario written over the one headed on line scenario, as over the empty one of a new file."""
        held = ScenarioMoved(text, scenario)
        return "".join([*held._lines[:held._at], *self._at_level(held._level_at(held._at), named), *held._lines[held._end:]])

    def _with(self, at: int, put: list[str]) -> str:
        above = self._lines[:at]
        if above and not above[-1].endswith("\n"):
            above[-1] += self._break
        return "".join([*above, *put, *self._lines[at:]])

    def _at_level(self, level: int, named: Callable[[str], str]) -> list[str]:
        """The scenario's lines, as named writes their links, its heading at level and each heading under it as far below it as it was."""
        lines = named(self.section).splitlines(keepends=True)
        shift, headings = level - self._level_at(self._at), {heading.at for heading in headings_in(lines)}
        return [shifted(line, shift) if at in headings else line for at, line in enumerate(lines)]

    def _section_end(self, at: int) -> int:
        """The line after the last one written in the section headed at at, a rule that parts it from the next left out."""
        level = self._level_at(at)
        end = next((heading.at for heading in self._headings if heading.at > at and heading.level <= level), len(self._lines))
        if heading_of(self._lines[at])[0] == "scenario":
            end = examples_end([line.rstrip("\r\n") for line in self._lines], at + 1, end)
        while end > at + 1 and (not self._lines[end - 1].strip() or _RULE.match(self._lines[end - 1])):
            end -= 1
        return end

    @property
    def _story_level(self) -> int:
        above = [heading for heading in self._headings if heading.at < self._at and heading_of(self._lines[heading.at])[0] == "story"]
        return above[-1].level if above else 0

    def _level_at(self, at: int) -> int:
        return self._heading_at(at).level

    def _heading_at(self, at: int) -> Heading:
        return next(heading for heading in self._headings if heading.at == at)
