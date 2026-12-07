"""ExampleNodeLines. The line a scenarios document writes one example on: its row of its Examples table, which an edit
of the example writes over, and no other line of the file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines
from harness.markdown.identity_mark import IdentityMark

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Example


class ExampleNodeLines(NodeLines):
    """*ExampleNodeLines* are the row of an Examples table one example is written on, the row carrying its identity,
    under the header row naming the table's columns; the graph places an example at its scenario's lines, so its row is
    found by the identity it carries. A field edited or a rename writes the cells of the row again under their columns,
    every other cell and the row's identity as written."""

    @property
    def _span(self) -> tuple[int, int]:
        identity = self._node.identity
        row = next((at for at, line in enumerate(self._stripped, start=1) if line.lstrip().startswith("|") and IdentityMark(line).identity == identity), 0)
        return row, row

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


def _cells(line: str) -> list[str]:
    """The cells of a table line, each without the spaces around it."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]
