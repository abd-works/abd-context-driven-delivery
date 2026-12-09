"""RealizationSpec: the spec a BDD realization document holds, read as the source of its spec until the spec is written
in code."""

from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.practices.bdd.model.nodes import DescribeBlock, Observation
from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

# How a BDD realization document is named: ``{scope}-bdd-realization.md``, in a ``.context`` folder.
_BDD_REALIZATION_ENDING = "-bdd-realization.md"
# The title a BDD realization writes its spec's name in: ``# BDD Realization — Comment Box``.
_TITLE = re.compile(r"^#\s+BDD Realization\s*[—–-]\s*(.+?)\s*$")
# What a describe tree's line writes before a node's name: the heading marks of the sketch notation, or the indentation
# of the indented one.
_LINE_MARKS = re.compile(r"^\s*#*\s*")


def is_bdd_realization(file: Path) -> bool:
    """Whether file is named as a BDD realization document."""
    return Path(file).name.endswith(_BDD_REALIZATION_ENDING)


class RealizationSpec:
    """The spec a BDD realization document draws: named by its title, its describe tree read in the sketch notation the
    realization fidelity writes it in, each node at the line of the document that writes it. A realization is the
    spec's source until development writes the spec in code, so BDD's node tools write their edits to its lines."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines()
        self.spec = SketchBddModel().parse(text)
        self.spec.name, self.title_line = self._title()
        self._place_nodes()

    def _title(self) -> tuple[str, int]:
        """The spec's name as the document's title writes it, and the title's line; the first line and no name when
        the document has no title."""
        for number, line in enumerate(self._lines, start=1):
            found = _TITLE.match(line)
            if found:
                return found.group(1), number
        return "", 1

    def _place_nodes(self) -> None:
        """Each node of the tree at the first line after the node before it that writes its name, in the order the
        document writes them; a block ends at the last line of what it holds."""
        self._cursor = self.title_line
        for description in self.spec.descriptions:
            self._place(description)

    def _place(self, node: DescribeBlock | Observation) -> int:
        node.line = self._line_writing(f"it {node.name}" if isinstance(node, Observation) else node.name)
        node.end_line = node.line
        if isinstance(node, DescribeBlock):
            for child in node.children_in_order():
                node.end_line = max(node.end_line, self._place(child))
        return node.end_line

    def _line_writing(self, written: str) -> int:
        for number in range(self._cursor + 1, len(self._lines) + 1):
            if _LINE_MARKS.sub("", self._lines[number - 1]).strip() == written:
                self._cursor = number
                return number
        return self._cursor
