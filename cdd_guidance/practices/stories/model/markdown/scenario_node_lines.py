"""ScenarioNodeLines. The lines a scenarios document writes one scenario on: its heading, the description under it, its
steps and its examples, which an edit to the scenario writes, and no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines

from cdd_guidance.practices.stories.model.markdown.map_reading import described
from cdd_guidance.practices.stories.model.markdown.markup import _CONTINUATION_INDENT, _LINE_BREAK, STEP_LINE, step_line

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
        """Put in step's line just after its last step line, after its heading when it has none. When that line was the
        scenario's last, the scenario's lines grow to hold the new one, so a step added next goes after it, not above."""
        start, end = self._span
        held = self.text
        steps = [at for at, line in enumerate(held) if at and STEP_LINE.match(line)]
        at = start + steps[-1] if steps else start
        added = [step_line(step)] if steps else ["", step_line(step)]
        self._replace(at + 1, at, added)
        if at >= end:
            self._node.source.end_line = at + len(added)

    def step_said(self, at: int, step: Step) -> bool:
        """Write step's line in place of its at-th step line, counting each And and But, keeping the line's indent and
        its line break; whether it has so many step lines, and so was written."""
        line = self._step_line(at)
        if line is None:
            return False
        held = self._stripped[line - 1]
        indent = held[: len(held) - len(held.lstrip())]
        self._replace(line, line, [indent + step_line(step) + (_LINE_BREAK if held.endswith(_LINE_BREAK) else "")])
        return True

    def continuation_put_after(self, at: int, step: Step) -> bool:
        """Put in step, an And or But, indented under the step it continues, just after its at-th step line, ending in
        a line break when a step line follows it, as the scenarios template writes it, the line above given one when it
        had none; whether it has so many step lines, and so was written."""
        line = self._step_line(at)
        if line is None:
            return False
        lines = self._stripped
        follows = line < len(lines) and bool(STEP_LINE.match(lines[line]))
        continued = _CONTINUATION_INDENT + step_line(step) + (_LINE_BREAK if follows else "")
        held = lines[line - 1]
        if held.endswith(_LINE_BREAK):
            self._replace(line + 1, line, [continued])
            return True
        self._replace(line, line, [held + _LINE_BREAK, continued])
        return True

    def _step_line(self, at: int) -> int | None:
        """The line of the file its at-th step line is on, counting each And and But; none past its last."""
        start, _ = self._span
        steps = [start + offset for offset, line in enumerate(self.text) if offset and STEP_LINE.match(line)]
        return steps[at] if 0 <= at < len(steps) else None

    def scenario_put_after(self, scenario: Scenario) -> None:
        """Put in scenario's heading, at the level of its own heading, just after its lines and the blank line that
        parts it from the next; every line below moves down."""
        start, end = self._span
        lines = self._stripped
        marks = _HEADING_MARKS.match(lines[start - 1])
        kind = "Scenario Outline" if scenario.is_outline else "Scenario"
        heading = f"{marks.group(0) if marks else '###'} {kind}: {scenario.name}"
        if end < len(lines) and not lines[end].strip():
            self._replace(end + 2, end + 1, [heading, ""])
            return
        self._replace(end + 1, end, ["", heading])

