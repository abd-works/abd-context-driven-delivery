"""DrawnBoard: the elements a node is drawn as on a Claude Whiteboard board, rekeyed in the text FileTexts keeps of it."""

from __future__ import annotations

from pathlib import Path

from typing import TYPE_CHECKING

from harness.graph.file_texts import FileTexts
from harness.whiteboard.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.persistent_node import PersistentNode


class DrawnBoard:
    """The elements of the ``.whiteboard`` file at path, in the text *FileTexts* keeps of it. A render keys each element
    by the hash of the names of the node it draws, from the root down (``ElementId.of``), so a node renamed is drawn at
    new keys, and so is every node under it: renaming rekeys their elements, the arrows that join them and their versions,
    and writes the new name in the node's own; the next render then finds each where a person left it."""

    def __init__(self, texts: FileTexts, path: Path) -> None:
        self._texts = texts
        self._path = path

    def node_renamed(self, node: "PersistentNode", change: "NodeChange") -> bool:
        """Write change, a rename of node, on the board: the elements of node and of every node under it rekeyed from
        the hash of their names before it to the hash after (``PersistentNode.board_keys_renamed``), and each line their
        elements write that the rename changes written as it reads after (``PersistentNode.board_lines_renamed``)."""
        keys, own = node.board_keys_renamed(change)
        return self.rekeyed(keys, own, change.node_name, node.name, node.board_lines_renamed(change))

    def rekeyed(self, keys: dict[str, str], own: set[str], old_name: str, new_name: str, lines: dict[str, str]) -> bool:
        """Rekey the board's elements by keys, each hash of a node's names before the rename to the hash after, writing
        new_name in the elements keyed by own and each of lines as it reads after; whether any element was keyed by one
        of keys, and so was written."""
        board = Whiteboard.from_text("".join(self._texts.of(self._path)))
        if not board.rekeyed(keys, own, old_name, new_name, lines):
            return False
        self._texts.write(self._path, board.save().splitlines(keepends=True))
        return True
