"""RealizationSpec: the spec a BDD realization document holds, read as the source of its spec until the spec is written
in code."""

from __future__ import annotations

import re

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.block_links import links_read
from cdd_guidance.practices.bdd.model.nodes import BehaviorNode, Observation
from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

# The title a BDD realization writes its spec's name in: ``# BDD Realization — Comment Box``.
_TITLE = re.compile(r"^#\s+BDD Realization\s*[—–-]\s*(.+?)\s*$")
# A heading of the notation: its marks, then its name.
_HEADING = re.compile(r"^(#+)\s+(.*?)\s*$")
# The heading level a realization heads its subjects at, one under its `## behavior driven development:` section.
_SUBJECT_DEPTH = 3


class RealizationSpec:
    """The spec a BDD realization document draws: named by its title, its describe tree read in the heading notation the
    realization fidelity writes it in, each node at the line of the document that writes it (*SketchBddModel*). A
    realization is the spec's source until development writes the spec in code, so BDD's node tools write their edits
    to its lines."""

    def __init__(self, text: str, numbered_from: int = 1) -> None:
        self._lines = text.splitlines()
        self.spec = SketchBddModel().numbered_read(text, numbered_from)
        self.spec.name, title_line = self._title()
        self.title_line = title_line + numbered_from - 1

    def _title(self) -> tuple[str, int]:
        """The spec's name as the document's title writes it, and the title's line; the first line and no name when
        the document has no title."""
        for number, line in enumerate(self._lines, start=1):
            found = _TITLE.match(line)
            if found:
                return found.group(1), number
        return "", 1


class RealizationBlocks:
    """*RealizationBlocks* reads one block of a BDD realization document standing alone, in the heading notation the
    realization writes its describe trees in, and renders it again as a render of the whole document writes it: the
    spec from its title, a describe or context from its heading, an `it` as the line of its fence that writes it. A
    node edit writes a realization through it, over the node's own lines (``PersistentNode.rendered``)."""

    def spec_read(self, lines: list[str], numbered_from: int = 1) -> BddModel:
        """The spec the realization lines write, from its title."""
        spec = RealizationSpec("\n".join(lines), numbered_from).spec
        spec.read_in = self
        return spec

    def block_read(self, lines: list[str], numbered_from: int = 1) -> BehaviorNode | None:
        """The block lines write, from its first line: an `it` line, or a heading and what it holds, each at the line
        of its file, lines' first numbered numbered_from; none for lines that open no block."""
        first = lines[0].strip() if lines else ""
        if first.startswith("it "):
            observation = Observation(first[3:].strip())
            observation.line = numbered_from
            observation.end_line = numbered_from + links_read(observation, lines[1:])
            observation.read_in = self
            return observation
        heading = _HEADING.match(first)
        if heading is None:
            return None
        held = SketchBddModel().tree_read(lines, len(heading.group(1)), 1, len(lines), numbered_from)
        block = held.descriptions[0] if held.descriptions else None
        if block is None:
            return None
        block.read_in = self
        return block

    def block_indented(self, block: BehaviorNode, depth: int) -> None:
        """Nothing for block, moved to depth levels under its spec: a render of the spec gives each heading the level
        of its place, where a spec in code indents the lines it read."""

    def block_rendered(self, block: BddModel | BehaviorNode) -> list[str]:
        """block as a render of the whole realization writes it: the spec under its title, a describe or context under
        its heading at the level it was read at, an `it` as its line."""
        if isinstance(block, BddModel):
            return [f"# BDD Realization — {block.name}", "", *SketchBddModel().render(block).splitlines()]
        if isinstance(block, Observation):
            return SketchBddModel().observation_lines(block)
        return "\n\n".join(SketchBddModel().heading_blocks(block, block.heading_depth or _SUBJECT_DEPTH)).splitlines()
