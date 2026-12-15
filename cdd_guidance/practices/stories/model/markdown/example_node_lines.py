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
