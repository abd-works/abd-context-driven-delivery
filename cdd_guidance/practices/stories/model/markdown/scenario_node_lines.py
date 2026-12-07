"""ScenarioNodeLines. The lines a scenarios document writes one scenario on: its heading, the description under it, its
steps and its examples, which an edit to the scenario writes, and no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines
from harness.markdown.identity_mark import IdentityMark

from cdd_guidance.practices.stories.model.markdown.map_reading import described
from cdd_guidance.practices.stories.model.markdown.markup import STEP_LINE, step_line

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Scenario, Step

_HEADING_MARKS = re.compile(r"^#{1,6}(?= )")


class ScenarioNodeLines(NodeLines):
    """*ScenarioNodeLines* are the lines a scenarios document writes one scenario on, as its read names them: its
    heading, a description under it, its steps, each a line starting with its keyword (``*Given*``), and its examples
    table. A step added goes after its last step line, a scenario added after its last line and the blank line that
    parts it from the next, each written as the scenarios document writes it."""

    def described(self, description: str) -> None:
        """Write description as the paragraph between its heading and its first step; no paragraph for an empty
        description."""
        held = self.text
        first = next((at for at, line in enumerate(held) if at and STEP_LINE.match(line)), len(held))
        paragraph = described(description) or [""]
        if first == len(held):
            paragraph = paragraph[:-1]
        self.write_over([held[0], *paragraph, *held[first:]])

    def taken_out(self) -> None:
        """Take its lines out of the file with the blank line that parts it from the next, every line after them moved
        up."""
        start, end = self._span
        lines = self._stripped
        if end < len(lines) and not lines[end].strip():
            end += 1
        self._replace(start, end, [])

    def step_put_after_its_steps(self, step: Step) -> None:
        """Put in step's line just after its last step line, after its heading when it has none."""
        start, end = self._span
        held = self.text
        steps = [at for at, line in enumerate(held) if at and STEP_LINE.match(line)]
        if steps:
            at = start + steps[-1]
            self._replace(at + 1, at, [step_line(step)])
            return
        self._replace(start + 1, start, ["", step_line(step)])

    def scenario_put_after(self, scenario: Scenario) -> None:
        """Put in scenario's heading, at the level of its own heading, just after its lines and the blank line that
        parts it from the next; every line below moves down."""
        start, end = self._span
        lines = self._stripped
        marks = _HEADING_MARKS.match(lines[start - 1])
        kind = "Scenario Outline" if scenario.is_outline else "Scenario"
        heading = IdentityMark(f"{marks.group(0) if marks else '###'} {kind}: {scenario.name}").on(scenario.identity)
        if end < len(lines) and not lines[end].strip():
            self._replace(end + 2, end + 1, [heading, ""])
            return
        self._replace(end + 1, end, ["", heading])

