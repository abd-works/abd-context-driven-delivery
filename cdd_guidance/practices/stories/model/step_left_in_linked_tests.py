"""StepLeftInLinkedTests: the story tests a scenario's ``Test:`` line links that an edit of one of its steps' words was not
written in, told rather than passed (card adba224851ea).

A step's words are written in each story test at the place the knowledge graph holds the step at there. Where the graph
holds no place of the step in a story test the scenario's source links, as when a graph opened by names has not read that
test's block, or holds a place that opens no step while the scenario's other steps there each open with one, as a place
left behind by an edit made by hand does, nothing was written and the edit was answered as written: in the guidance panel's
page story tests a renamed Then and the And under it kept their old words, with nobody told. A scenario whose source links
no story test of the format, and a test that says none of its steps' words at all (issue #260), still have nothing to
write.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.markdown.format import Format

from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

if TYPE_CHECKING:
    from harness.graph.location import Location

    from cdd_guidance.practices.stories.model.story_map import Scenario, Step


class StepLeftInLinkedTests:
    """*StepLeftInLinkedTests* refuses step's edit in format (*StoryTestLeft*) where a story test its scenario links was
    left without it, so the change waits for graph.synch and the edit's answer names the test."""

    def __init__(self, step: Step, scenario: Scenario, steps: list[Step], format: str) -> None:
        self._step = step
        self._scenario = scenario
        # The scenario's steps, each followed by those chained onto it, in the order its scenarios file writes them.
        self._steps = steps
        self._format = format
        self._opened = step.story_map.opened

    def refused(self, unsaid: list[Location]) -> StoryTestLeft | None:
        """The refusal of the first story test left without the edit, given unsaid, the places the graph gives the step
        that open no step there; none when every test the scenario links took it or has nothing to take."""
        unplaced = self._linked_without_place()
        if unplaced:
            return StoryTestLeft(f"the Test: line of the scenario {self._scenario.name} names this story test, which holds no place of the step '{self._step.words_in_code}', so its words are not written there: read that test into the graph, or write the step in it, then call graph.synch", file=unplaced[0])
        for at in unsaid:
            if self._steps_open_beside(at.file):
                return StoryTestLeft(f"line {at.line}, the place the graph gives the step '{self._step.words_in_code}', opens no step while the scenario's other steps there each open with one, so its words are not written there: say them in its test there, then call graph.synch", file=at.file)
        return None

    def _linked_without_place(self) -> list[str]:
        """Each story test of format on disk that the scenario's Test: line names and that holds no place of the step,
        neither its own nor one that says another step (*SaidOtherwise*), unless the test writes the scenario with
        another number of steps, where a step may have no place of its own there."""
        placed = {Path(at.file).as_posix() for _, at in self._opened.code_places_of(self._step.read_path, self._format)}
        root = self._step._source_root
        return [file for file in self._linked() if file not in placed and (root / file).is_file() and not self._opened.says_otherwise(self._step, file) and not self._writes_other_steps(file)]

    def _linked(self) -> list[str]:
        """The story tests of format the scenario's Test: line names, each as written there."""
        return [Path(file).as_posix() for file in self._scenario.test_files if Format.from_extension(Path(file).suffix).name == self._format]

    def _writes_other_steps(self, file: str) -> bool:
        """Whether file writes the scenario's block with more or fewer steps than its scenarios file."""
        written = [step for chain in self._scenario.steps_written_in_code(self._format, file) for step in chain]
        return bool(written) and len(written) != len(self._steps)

    def _steps_open_beside(self, file: str) -> bool:
        """Whether another step of the scenario opens with its own call at the place the graph gives it in file."""
        others = [step for step in self._steps if step is not self._step and step.read_path]
        return any(step.opens_at(holder, at) for step in others for holder, at in self._opened.code_places_of(step.read_path, self._format) if at.file == file)
