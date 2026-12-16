"""ExampleNodeLines. The line a scenarios document writes one example on: its row of its Examples table, and the table
down to it, which an edit of the example is rendered over, and no other line of the file."""

from __future__ import annotations

import re

from harness.graph.node_lines import NodeLines

from cdd_guidance.practices.stories.model.markdown.scenario_file import heading_of

# The line of dashes under a table's header row.
_DASHES = re.compile(r"^\|[\s:|-]+\|$")


class ExampleNodeLines(NodeLines):
    """*ExampleNodeLines* are the row of an Examples table one example is written on, under the header row naming the
    table's columns; the graph places an example at its scenario's lines, so its row is the one at the example's place
    among its scenario's examples, counting the rows of the tables in those lines below their header rows. A field
    edited or a rename writes the cells of the row again under their columns, every other cell as written."""

    @property
    def _span(self) -> tuple[int, int]:
        start, _ = super()._span
        if start and self._is_row(start):
            return start, start
        edge = self._in_graph.edge_index.direct_edge(self._node)
        if edge is None:
            return 0, 0
        place = next(at for at, held in enumerate(self._in_graph.edge_index.from_parent(edge.kind, edge.parent)) if held.child is self._node)
        rows = self._rows_under(super()._span[0])
        return (rows[place], rows[place]) if place < len(rows) else (0, 0)

    def _is_row(self, line: int) -> bool:
        """Whether line is a row of a table below its header, where the graph places an example of an outline's own
        Examples table; the graph places any other example at its scenario's lines."""
        lines = self._stripped
        return 1 < line <= len(lines) and lines[line - 1].lstrip().startswith("|") and lines[line - 2].lstrip().startswith("|") and not _DASHES.match(lines[line - 1].strip())

    def _rows_under(self, heading: int) -> list[int]:
        """The rows of the tables under the scenario's heading at line heading, such as those under its ``Examples``
        heading, up to the next heading of its level or above but an Examples heading, which a scenarios file's reading
        reads as the scenario's own at any level (*ExamplesTable*): each table line but its header and the line of
        dashes under it. 37 of this repository's scenarios files write ``#### Examples`` under ``#### Scenario
        Outline`` (card af5f9589588c)."""
        lines = self._stripped
        level = _level(lines[heading - 1])
        rows = []
        for at in range(heading + 1, len(lines) + 1):
            line, above = lines[at - 1].lstrip(), lines[at - 2].lstrip()
            if line.startswith("#") and _level(line) <= level and heading_of(line)[0] != "examples":
                break
            if line.startswith("|") and above.startswith("|") and not _DASHES.match(line):
                rows.append(at)
        return rows

    def taken_out_with_emptied_table(self) -> None:
        """Take its row out of its table; when it is the table's last, take out the table, the heading of its group
        when nothing else stands under that heading, and the Examples heading over them when no other table is left
        under it, with the blank lines after them, so no empty table or heading stays behind for a read to find no
        examples under. An outline's own table keeps its header, since its steps take their values from its columns:
        ``take_out`` takes its row alone."""
        row, _ = self._span
        lines = self._stripped
        top, last = row, row
        if not row:
            self.take_out()
            return
        while top > 1 and lines[top - 2].lstrip().startswith("|"):
            top -= 1
        while last < len(lines) and lines[last].lstrip().startswith("|"):
            last += 1
        if last - top > 2:
            self.take_out()
            return
        start = self._headings_emptied(top, last)
        end = last
        while end < len(lines) and not lines[end].strip():
            end += 1
        if end == len(lines):
            while start > 1 and not lines[start - 2].strip():
                start -= 1
        self._replace(start, end, [])

    def _headings_emptied(self, top: int, last: int) -> int:
        """The first line to take out with the table on lines top to last: the heading of its group just above it, and
        the Examples heading above that when the next line written after the table is no table of it, but a heading of
        its level or above, or the file's end."""
        lines = self._stripped
        start, above = top, _written_above(lines, top)
        if above and heading_of(lines[above - 1])[0] == "heading":
            start, above = above, _written_above(lines, above)
        if not above or heading_of(lines[above - 1])[0] != "examples":
            return start
        below = next((at for at in range(last + 1, len(lines) + 1) if lines[at - 1].strip()), None)
        ends = below is None or (lines[below - 1].lstrip().startswith("#") and _level(lines[below - 1]) <= _level(lines[above - 1]))
        return above if ends else start


def _written_above(lines: list[str], line: int) -> int:
    """The last line above line that is not blank, counted from 1; 0 when none is."""
    return next((at for at in range(line - 1, 0, -1) if lines[at - 1].strip()), 0)


class ExampleTableLines(ExampleNodeLines):
    """*ExampleTableLines* are the lines of the table an example is written in, from its header row down to the
    example's own row: the span the markdown adapter reads the example from and renders it over, so a field edited
    or a rename writes its row again under the columns the header names."""

    @property
    def _span(self) -> tuple[int, int]:
        _, row = super()._span
        if not row:
            return 0, 0
        lines = self._stripped
        top = row
        while top > 1 and lines[top - 2].lstrip().startswith("|"):
            top -= 1
        return top, row


def _level(line: str) -> int:
    """How many marks open a heading line."""
    return len(line.lstrip()) - len(line.lstrip().lstrip("#"))
