"""ScenarioNodeLines. The lines a scenarios document writes one scenario on: its heading, the description under it, its
steps and its examples, which an edit to the scenario writes, and no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines

from cdd_guidance.practices.stories.model.markdown.markup import _LINE_BREAK, STEP_LINE, step_line
from cdd_guidance.practices.stories.model.markdown.scenario_file import heading_of

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Scenario, Step

_HEADING_MARKS = re.compile(r"^#{1,6}(?= )")


class ScenarioNodeLines(NodeLines):
    """*ScenarioNodeLines* are the lines a scenarios document writes one scenario on, as its read names them: its
    heading, a description under it, its steps, each a line starting with its keyword (``*Given*``), and its examples
    table. A step added goes after its last step line, a scenario added after its last line and the blank line that
    parts it from the next, each written as the scenarios document writes it."""

    def rendered_over(self, before: list[str], after: list[str]) -> bool:
        """Write the lines the edit changed, as every node's lines are written (*NodeLines* ``rendered_over``), then take
        out each heading inside the scenario that heads nothing (``headings_heading_nothing_taken_out``)."""
        written = super().rendered_over(before, after)
        if written:
            self.headings_heading_nothing_taken_out()
        return written

    def headings_heading_nothing_taken_out(self) -> None:
        """Take out each heading of its own inside the scenario, below the scenario's heading, under which only blank
        lines stand up to the next heading of its level or above, or the end of the file, with the blank lines after it:
        such a heading is left when the block of steps it headed, such as an ``##### Example:``, was written as a
        scenario of its own and its steps removed, and it is no node, so no node tool could take it out. At the end of
        the file the blank lines above it go too, so the file ends as it did before the block."""
        start, _ = self._span
        if not start:
            return
        while True:
            lines = self._stripped
            emptied = _heading_heading_nothing(lines, start)
            if emptied is None:
                return
            first, last = emptied
            if last == len(lines):
                while first > start + 1 and not lines[first - 2].strip():
                    first -= 1
            self._replace(first, last, [])

    def step_taken_out(self, step: NodeLines) -> None:
        """Take out step's lines, the line a step of the scenario opens with and the lines chained onto it, or a step
        chained onto one; then end the step line above them without a markdown line break when no step line follows it
        now, as the scenarios template writes a step no other step follows (card 1ea6ea9a7095); then take out each
        heading of the scenario left heading nothing (``headings_heading_nothing_taken_out``)."""
        above = step._span[0] - 1
        step.take_out()
        self._line_break_taken_off(above)
        self.headings_heading_nothing_taken_out()

    def _line_break_taken_off(self, at: int) -> None:
        """End line at of the file without its markdown line break when it is a step line that ends in one and no step
        line follows it."""
        lines = self._stripped
        if at < 1 or at > len(lines):
            return
        line = lines[at - 1]
        following = lines[at] if at < len(lines) else ""
        if STEP_LINE.match(line) and line.endswith(_LINE_BREAK) and not STEP_LINE.match(following):
            self._replace(at, at, [line[:-len(_LINE_BREAK)]])

    def taken_out(self) -> None:
        """Take its lines out of the file with the blank line that parts it from the next, every line after them moved
        up."""
        start, end = self._span
        lines = self._stripped
        if end < len(lines) and not lines[end].strip():
            end += 1
        self._replace(start, end, [])

    def move_before(self, other: NodeLines) -> None:
        """Move its lines, with the blank lines that part them from the next, to just before other's, every node of the
        file between them moved with them (*NodeLines* ``_move_block``). The last scenario of its story, with no blank
        line after it, takes the blank lines that parted it from the one above along, put in just after it, so every
        scenario is still parted from the next as before."""
        start, end = self._span
        target, lines = other._span[0], self._stripped
        if start <= target <= end + 1:
            return
        gap = next((at for at in range(end, len(lines)) if lines[at].strip()), len(lines))
        if gap > end and gap < len(lines):
            self._move_block(start, gap, target, self._file_lines[start - 1:gap])
            return
        above = next((at + 1 for at in range(start - 2, -1, -1) if lines[at].strip()), 1) + 1
        self._move_block(start, end, target, self._file_lines[start - 1:end])
        if target < above < start:
            moved = end - start + 1
            self._move_block(above + moved, end, target + moved, self._file_lines[above + moved - 1:end])

    def step_put_after_its_steps(self, step: Step) -> None:
        """Put in step's line just after its last step line, after its heading when it has none. The step line above it
        ends in a markdown line break, as the scenarios template ends every step line another follows, so the two do
        not run into one line (card 890959b3ddf7). When that line was the scenario's last, the scenario's lines grow to
        hold the new one, so a step added next goes after it, not above."""
        start, end = self._span
        held = self.text
        steps = [at for at, line in enumerate(held) if at and STEP_LINE.match(line)]
        if not steps:
            at = start + _described_until(held)
            self._replace(at + 1, at, ["", step_line(step)])
            if at >= end:
                self._node.source.end_line = at + 2
            return
        at, above = start + steps[-1], held[steps[-1]]
        self._replace(at, at, [above if above.endswith(_LINE_BREAK) else above + _LINE_BREAK, step_line(step)])
        if at >= end:
            self._node.source.end_line = at + 1

    def scenario_put_after(self, scenario: Scenario) -> None:
        """Put in scenario, its heading at the level of its own heading and the steps and examples it has under it as
        the scenarios template writes them, just after its lines and the blank line that parts it from the next; every
        line below moves down."""
        _, end = self._span
        lines = self._stripped
        put = self._written_at_own_level(scenario)
        if end < len(lines) and not lines[end].strip():
            self._replace(end + 2, end + 1, [*put, ""])
            return
        self._replace(end + 1, end, ["", *put])

    def scenario_put_before(self, scenario: Scenario) -> None:
        """Put in scenario, a scenario added before this one in one edit, as ``scenario_put_after`` writes it, just
        before this one's heading, parted from it by a blank line; this scenario and every line below move down."""
        start, _ = self._span
        self._replace(start, start - 1, [*self._written_at_own_level(scenario), ""])

    def _written_at_own_level(self, scenario: Scenario) -> list[str]:
        """The lines scenario is written on, its heading at the level of this scenario's own heading and the steps and
        examples it has under it, as the scenarios template writes them."""
        marks = _HEADING_MARKS.match(self._stripped[self._span[0] - 1])
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario

        written = MarkdownScenario.copy_of(scenario)
        return [written.heading(marks.group(0) if marks else "###"), *(written.template_lines()[1:-1] if scenario.steps else [])]



def _described_until(held: list[str]) -> int:
    """The place, among held, a scenario's lines from its heading, of the last line of the description under its
    heading; 0, its heading, when it has none. A step put in a scenario with no steps goes after it, so a description
    given before the first step stays above the steps (card 10009186a00f)."""
    last = 0
    for at, line in enumerate(held[1:], start=1):
        if line.lstrip().startswith(("#", "|", "```")):
            break
        if line.strip():
            last = at
    return last


def _level(line: str) -> int:
    """How many marks open a heading line; none for a line that is no heading."""
    marks = _HEADING_MARKS.match(line)
    return len(marks.group(0)) if marks else 0


def _heading_heading_nothing(lines: list[str], start: int) -> tuple[int, int] | None:
    """The first heading of the scenario whose heading is line start, a heading of no part a scenarios file reads (a
    scenario, background or examples), below the scenario's level, under which only blank lines stand up to the next
    heading of its level or above, or the end of the file: its line and the last blank line after it; none when the
    scenario has none."""
    own = _level(lines[start - 1])
    for at in range(start + 1, len(lines) + 1):
        level = _level(lines[at - 1])
        if level and level <= own:
            return None
        if level and heading_of(lines[at - 1])[0] == "heading":
            following = next((after for after in range(at + 1, len(lines) + 1) if lines[after - 1].strip()), None)
            if following is None or 0 < _level(lines[following - 1]) <= level:
                return at, (following - 1 if following is not None else len(lines))
    return None
