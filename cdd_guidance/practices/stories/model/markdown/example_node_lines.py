"""ExampleNodeLines. The line a scenarios document writes one example on: its row of its Examples table, which an edit
of the example writes over, and no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines
from harness.markdown.identity_mark import IdentityMark

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Example

# The line of dashes under a table's header row.
_DASHES = re.compile(r"^\|[\s:|-]+\|$")


class ExampleNodeLines(NodeLines):
    """*ExampleNodeLines* are the row of an Examples table one example is written on, under the header row naming the
    table's columns; the graph places an example at its scenario's lines, so its row is the one at the example's place
    among its scenario's examples, counting the rows of the tables in those lines below their header rows. A field
    edited or a rename writes the cells of the row again under their columns, every other cell as written."""

    @property
    def _span(self) -> tuple[int, int]:
        edge = self._in_graph.edge_index.direct_edge(self._node)
        if edge is None:
            return 0, 0
        place = next(at for at, held in enumerate(self._in_graph.edge_index.from_parent(edge.kind, edge.parent)) if held.child is self._node)
        rows = self._rows_under(super()._span[0])
        return (rows[place], rows[place]) if place < len(rows) else (0, 0)

    def _rows_under(self, heading: int) -> list[int]:
        """The rows of the tables under the scenario's heading at line heading, such as those under its ``Examples``
        heading, up to the next heading of its level or above: each table line but its header and the line of dashes
        under it."""
        lines = self._stripped
        level = _level(lines[heading - 1])
        rows = []
        for at in range(heading + 1, len(lines) + 1):
            line, above = lines[at - 1].lstrip(), lines[at - 2].lstrip()
            if line.startswith("#") and _level(line) <= level:
                break
            if line.startswith("|") and above.startswith("|") and not _DASHES.match(line):
                rows.append(at)
        return rows

    def row_written(self, example: Example) -> bool:
        """Write each cell of example's row its table names a column for, the rest of the row as written; whether its
        row is written in the file, and so was written."""
        row, _ = self._span
        if not row:
            return False
        held = self._stripped[row - 1]
        mark = held[len(IdentityMark(held).words.rstrip()):]
        written = dict(zip(self._header(row), _cells(IdentityMark(held).words)))
        written.update({column: value.replace("|", "/") for column, value in example.row.items() if column in written})
        self._replace(row, row, ["| " + " | ".join(written.values()) + " |" + mark])
        return True

    def _header(self, row: int) -> list[str]:
        """The columns the header row of the table holding row names: the first of the table's lines."""
        lines = self._stripped
        top = row
        while top > 1 and lines[top - 2].lstrip().startswith("|"):
            top -= 1
        return _cells(IdentityMark(lines[top - 1]).words)


def _level(line: str) -> int:
    """How many marks open a heading line."""
    return len(line.lstrip()) - len(line.lstrip().lstrip("#"))


def _cells(line: str) -> list[str]:
    """The cells of a table line, each without the spaces around it."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]
