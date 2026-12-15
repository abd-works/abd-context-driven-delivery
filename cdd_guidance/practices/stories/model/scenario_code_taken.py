"""ScenarioCodeTaken. What a removal of a scenario, or of the row of an outline a story test writes as one, takes out of
the story tests that a person wrote there: the code of its steps, which the answer names, and any line of its block
outside them, such as a helper or a comment, for which the removal is refused until the person says to take it too."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from cdd_guidance.practices.stories.model.story_calls import says_no_code

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock


class LineTaken(NamedTuple):
    """One line a person wrote in a scenario's block: the story test that holds it, its number there, the line, and
    whether a step of the scenario holds it."""

    file: str
    number: int
    line: str
    in_step: bool


class ScenarioCodeTaken:
    """*ScenarioCodeTaken* is the lines people wrote in the blocks that write the scenarios at paths, by code format, in
    the story tests of opened's story map."""

    def __init__(self, opened: OpenedStoryMap, paths: dict[str, list[str]]) -> None:
        self._opened = opened
        self.lines = [line for format, held in paths.items() for path in held for line in self._written_at(path, format)]

    @property
    def outside_steps(self) -> LineTaken | None:
        """The first line that no step of the scenario holds; none when its steps hold every one."""
        return next((line for line in self.lines if not line.in_step), None)

    @property
    def by_file(self) -> list[tuple[str, list[tuple[int, str]]]]:
        """Each story test with the lines it loses, by their numbers there."""
        taken: dict[str, dict[int, str]] = {}
        for line in self.lines:
            taken.setdefault(line.file, {})[line.number] = line.line
        return [(file, sorted(lines.items())) for file, lines in taken.items()]

    def _written_at(self, path: str, format: str) -> list[LineTaken]:
        in_steps = {(block.file, block.line + at) for block in self._step_blocks(path, format) for at in range(len(block.text))}
        return [
            LineTaken(block.file, block.line + at, line, (block.file, block.line + at) in in_steps)
            for block in self._opened.story_test_blocks(path, format)
            for at, line in enumerate(block.text)
            if at > _opening_through(block.text) and not says_no_code(line)
        ]

    def _step_blocks(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block of each step the story tests of format write under the scenario at path, and of each chained onto one."""
        blocks, place = [], 1
        while self._opened.holds_at(step := f"{path}/step-{place}"):
            blocks += [*self._opened.story_test_blocks(step, format), *self._step_blocks(step, format)]
            place += 1
        return blocks


def _opening_through(block: list[str]) -> int:
    """The last line a scenario's call opens its block on, counted from its first: more than one for a call written over
    several lines, or one a decorated function opens."""
    return next((at for at, line in enumerate(block) if line.rstrip().endswith((":", "{"))), 0)
