"""BehaviorHierarchyModel: the behavior fidelity's markdown, a describe tree written as an indented behavior hierarchy."""

from __future__ import annotations

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from harness.guidance.practice_formats import Written

# Two spaces of indent for each level of the tree.
_INDENT = "  "


class BehaviorHierarchyModel(BddModel):
    """*BehaviorHierarchyModel* reads and writes the plain-English behavior hierarchy the behavior fidelity starts from
    and writes in markdown: a subject at the margin opens a describe, each line indented under it a state (a context),
    and each `it` line an observation of the block it is indented under, two spaces a level, as in
    ``_examples/examples.ts``. The realization fidelity's markdown is a realization document in headings, which
    *BddModel* reads, so each fidelity's markdown reads back what that fidelity writes."""

    def parse(self, text: str, file: str = "") -> BddModel:
        """The describe tree the hierarchy text writes, each node at the line that writes it; a blank line, a comment
        or a heading holds no node."""
        self.descriptions = []
        open_blocks: list[tuple[int, Description | Context]] = []
        for number, raw in enumerate(text.splitlines(), start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith(("#", "//", "<!--", "Fidelity:")):
                continue
            level = (len(raw) - len(raw.lstrip(" "))) // len(_INDENT)
            open_blocks = [(at, block) for at, block in open_blocks if at < level]
            if stripped.startswith("it "):
                if open_blocks:
                    _placed(open_blocks[-1][1].add_child("it", stripped[3:].strip()), number)
                continue
            if level == 0 or not open_blocks:
                block = self.add_child("description", stripped)
            else:
                block = open_blocks[-1][1].add_child("context", stripped)
            open_blocks.append((level, _placed(block, number)))
        return self

    def render(self, canonical: BddModel, written: Written = Written()) -> str:
        """canonical's describe tree as an indented hierarchy, each subject at the margin and each state and `it` one
        level under the block that holds it, in the order its file has them; refused for a finished spec, whose test
        bodies a hierarchy loses."""
        canonical.refuse_losing_bodies()
        return "\n".join(line for description in canonical.descriptions for line in _lines(description, "")) + "\n"


def _lines(block: Description | Context, pad: str) -> list[str]:
    """block's own line, then each child's one level under it."""
    lines = [f"{pad}{block.name}"]
    for child in block.children_in_order():
        if isinstance(child, Observation):
            lines.append(f"{pad}{_INDENT}it {child.name}")
        else:
            lines.extend(_lines(child, pad + _INDENT))
    return lines


def _placed(node: Description | Context | Observation, number: int) -> Description | Context | Observation:
    """node at the line number that writes it."""
    node.line = node.end_line = number
    return node
