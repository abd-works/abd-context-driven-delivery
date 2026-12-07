"""RowAnchor. Which Stories nodes a row of a page that shows the story map is about, by the identity the row writes: a
design canvas's story explorer writes, at the end of each row, the identity of the epic, story, scenario, example or
steps it shows (``id:sc-4k2p9x``), and a person's comment on the row is anchored to the row's text, identity and all. A
row's words never name a node: a step reworded, or two scenarios of one name, would point the comment at the wrong one."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List

from harness.markdown.identity_mark import IDENTITY_SHAPE

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# How a row writes the identity of a node it shows.
ROW_IDENTITY_MARK = "id:"
_ROW_IDENTITY = re.compile(rf"\b{ROW_IDENTITY_MARK}({IDENTITY_SHAPE})\b")


class RowAnchor:
    """The anchor of a comment on a row: the row's text as the comment shows it, with the identities the row writes."""

    def __init__(self, anchor: str) -> None:
        self.anchor = anchor

    @property
    def identities(self) -> List[str]:
        """Each identity the anchor's row writes, in the order written, each once; none for a row that writes none."""
        return list(dict.fromkeys(_ROW_IDENTITY.findall(self.anchor)))

    def nodes_on(self, tree: "StoryTree") -> List["Node"]:
        """The Stories node of tree carrying each identity the row writes, in the order the row writes them: one node for
        each, though the node is read from several formats."""
        held = (tree.stories.in_graph.node_with_identity(identity) for identity in self.identities)
        return [node for node in held if node is not None]


def row_identities(identities: List[str]) -> str:
    """The text a row writes after its words for the nodes it shows, carrying each one's identity; empty for none."""
    return " ".join(f"{ROW_IDENTITY_MARK}{identity}" for identity in identities if identity)
