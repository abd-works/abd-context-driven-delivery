"""RowAnchor. Which Stories nodes a row of a page that shows the story map is about, by the path the row writes: a
design canvas's story explorer writes, at the end of each row, the path of the epic, story, scenario, example or steps
it shows (``id:sell-books/fill-cart/add-book-to-cart/add-one-book``), and a person's comment on the row is anchored to
the row's text, path and all. A row's words never name a node: a step reworded, or two scenarios of one name under two
stories, would point the comment at the wrong one."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# How a row writes the path of a node it shows: after a space or the row's start, or inside brackets, as a comment
# quotes it, "(id:choose-lines/display-plans/see-the-plan-catalog/step-2) — Story explorer, row 14 of 32".
ROW_PATH_MARK = "id:"
_ROW_PATH = re.compile(rf"(?<![^\s(\[]){ROW_PATH_MARK}([^\s,;()\[\]]+)")


class RowAnchor:
    """The anchor of a comment on a row: the row's text as the comment shows it, with the paths the row writes."""

    def __init__(self, anchor: str) -> None:
        self.anchor = anchor

    @property
    def paths(self) -> List[str]:
        """Each path the anchor's row writes, in the order written, each once; none for a row that writes none."""
        return list(dict.fromkeys(_ROW_PATH.findall(self.anchor)))

    def nodes_on(self, tree: "StoryTree") -> List["Node"]:
        """The Stories node of tree at each path the row writes, in the order the row writes them; a path no node is at
        names none."""
        held = (tree.stories.in_graph.node_at_path(path) for path in self.paths)
        return [node for node in held if node is not None]
