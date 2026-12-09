"""RealizationSpec: the spec a BDD realization document holds, read as the source of its spec until the spec is written
in code."""

from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.nodes import BehaviorNode, DescribeBlock, Observation
from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

# How a BDD realization document is named: ``{scope}-bdd-realization.md``, in a ``.context`` folder.
_BDD_REALIZATION_ENDING = "-bdd-realization.md"
# The title a BDD realization writes its spec's name in: ``# BDD Realization — Comment Box``.
_TITLE = re.compile(r"^#\s+BDD Realization\s*[—–-]\s*(.+?)\s*$")
# What a describe tree's line writes before a node's name: the heading marks of the sketch notation, or the indentation
# of the indented one.
_LINE_MARKS = re.compile(r"^\s*#*\s*")
# A line that ends the block above it: a heading, or the comment that names the spec of the tree under it.
_BLOCK_END = re.compile(r"^\s*(#|<!--)")
# A heading of the sketch notation: its marks, then its name.
_HEADING = re.compile(r"^(#+)\s+(.*?)\s*$")
# The section a realization writes its describe trees in, whose subjects are headed one level below it.
_SECTION = "## behavior driven development:"
_SUBJECT_DEPTH = 3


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
        """Place node and every node under it: an `it` at the line in its fence that writes it, its whole span; a
        describe or context from its heading to the last line it holds before the next heading, its fences closed."""
        node.line = self._line_writing(f"it {node.name}" if isinstance(node, Observation) else node.name)
        node.end_line = node.line
        if isinstance(node, DescribeBlock):
            for child in node.children_in_order():
                node.end_line = max(node.end_line, self._place(child))
            node.end_line = self._last_held_after(node.end_line)
        return node.end_line

    def _last_held_after(self, line: int) -> int:
        """The last line that is not blank from line up to the next heading or spec comment, or the document's end."""
        last = line
        for number in range(line + 1, len(self._lines) + 1):
            written = self._lines[number - 1]
            if _BLOCK_END.match(written):
                break
            if written.strip():
                last = number
        return last

    def _line_writing(self, written: str) -> int:
        for number in range(self._cursor + 1, len(self._lines) + 1):
            if _LINE_MARKS.sub("", self._lines[number - 1]).strip() == written:
                self._cursor = number
                return number
        return self._cursor


class RealizationBlocks:
    """*RealizationBlocks* reads one block of a BDD realization document standing alone, in the heading notation the
    realization writes its describe trees in, and renders it again as a render of the whole document writes it: the
    spec from its title, a describe or context from its heading, an `it` as the line of its fence that writes it. A
    node edit writes a realization through it, over the node's own lines (``PersistentNode.rendered``)."""

    def __init__(self) -> None:
        # The heading level each describe or context read was written at, which its render writes it at again.
        self._depths: dict[int, int] = {}

    def spec_read(self, lines: list[str]) -> BddModel:
        """The spec the realization lines write, from its title."""
        spec = RealizationSpec("\n".join(lines)).spec
        spec.read_in = self
        return spec

    def block_read(self, lines: list[str]) -> BehaviorNode | None:
        """The block lines write, from its first line: an `it` line, or a heading and what it holds; none for lines
        that open no block."""
        first = lines[0].strip() if lines else ""
        if first.startswith("it "):
            observation = Observation(first[3:].strip())
            observation.line = observation.end_line = 1
            observation.read_in = self
            return observation
        heading = _HEADING.match(first)
        if heading is None:
            return None
        depth = len(heading.group(1))
        held = RealizationSpec("\n".join([_SECTION, "", *(_heading_moved(line, _SUBJECT_DEPTH - depth) for line in lines)])).spec
        block = held.descriptions[0] if held.descriptions else None
        if block is None:
            return None
        for read in [block, *_blocks_under(block)]:
            read.line, read.end_line = read.line - 2, read.end_line - 2
        block.read_in = self
        self._depths[id(block)] = depth
        return block

    def block_rendered(self, block: BddModel | BehaviorNode) -> list[str]:
        """block as a render of the whole realization writes it: the spec under its title, a describe or context under
        its heading at the level it was read at, an `it` as its line."""
        if isinstance(block, BddModel):
            return [f"# BDD Realization — {block.name}", "", *SketchBddModel().render(block).splitlines()]
        if isinstance(block, Observation):
            return [f"it {block.name}"]
        return "\n\n".join(SketchBddModel().heading_blocks(block, self._depths.get(id(block), _SUBJECT_DEPTH))).splitlines()


def _heading_moved(line: str, by: int) -> str:
    """line, a heading moved by levels deeper, at the first level at least; any other line as it is."""
    heading = _HEADING.match(line)
    if heading is None:
        return line
    return f"{'#' * max(1, len(heading.group(1)) + by)} {heading.group(2)}"


def _blocks_under(block: DescribeBlock) -> list[BehaviorNode]:
    """Every context and `it` under block, at any depth."""
    under = list(block.children_blocks())
    return [*under, *(deeper for child in under for deeper in _blocks_under(child))]
