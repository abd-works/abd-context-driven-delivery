"""DrawnCells: the cells a node is drawn as in a draw.io file, renamed in place in the text FileTexts keeps of it."""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from typing import TYPE_CHECKING

from harness.graph.file_texts import FileTexts

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.persistent_node import PersistentNode

# The attributes of a cell that name a cell by its id: its own, the cell it sits in, and the ends of a link.
_NAMING_ATTRIBUTES = ("id", "parent", "source", "target")
# A cell's label: a plain cell writes it as its value, a cell wrapped to carry a link as its wrapper's label.
_LABEL_OF = {"mxCell": "value", "UserObject": "label"}
_ESCAPED = {'"': "&quot;"}


class DrawnCells:
    """The cells of the draw.io file at path, in the text *FileTexts* keeps of it. A render gives each node's cell an id
    spelled from the node's place in its model, and each cell drawn inside it, such as a story's actor, an id under
    that one, so renaming a node renames its cell's id, every id under it, and every parent, source and target that
    names one of them; the next render then finds the cell's place and links where it left them. The text is changed in
    place, every other character as it was."""

    def __init__(self, texts: FileTexts, path: Path) -> None:
        self._texts = texts
        self._path = path

    def node_renamed(self, node: "PersistentNode", change: "NodeChange") -> bool:
        """Write change, a rename of node, on every cell that draws node: the one its kind's id names (``cell_id_of``),
        with the cells inside it (``inner_cell_ids_of``), and each that draws it again (``redrawn_cell_ids_of``);
        whether every one of them was written. Each cell keyed by its path among others', such as an arrow between two
        screens, is given its new id where the drawing draws it (``joined_cell_ids_renamed``)."""
        old, new = (change.node_path, change.node_name), (node.graph_path, node.name)
        inside = (node.inner_cell_ids_of(*old), node.inner_cell_ids_of(*new))
        redrawn = zip(node.redrawn_cell_ids_of(*old), node.redrawn_cell_ids_of(*new))
        written = all([self.renamed(node.cell_id_of(*old), node.cell_id_of(*new), old[1], new[1], inside), *(self.renamed(was, now, old[1], new[1]) for was, now in redrawn)])
        for was, now in node.joined_cell_ids_renamed(change):
            self.moved(was, now)
        return written

    def moved(self, old_id: str, new_id: str) -> None:
        """Give the cell whose id is old_id new_id, with every parent, source and target that names it, its label as
        it was; nothing for a drawing that draws no such cell."""
        text = "".join(self._texts.of(self._path))
        ids = (escape(old_id, _ESCAPED), escape(new_id, _ESCAPED))
        moved = _ids_moved(text, ids, (f"{ids[0]}/", f"{ids[1]}/"))
        if moved != text:
            self._texts.write(self._path, moved.splitlines(keepends=True))

    def renamed(self, old_id: str, new_id: str, old_name: str, new_name: str, inside: tuple[str, str] | None = None) -> bool:
        """Write new_name where the label of the cell whose id is old_id first writes old_name as a whole word, the
        rest of the label, such as a class card's stereotype and members, as it was, and give the cell new_id and every
        cell drawn inside it an id under new_id; whether the file draws a cell with old_id whose label writes old_name,
        and so was written. inside names how the ids of the cells drawn inside it start, before the rename and after
        it, such as an aggregate's cards' `ordering-custom-order--`; by default its id and a `/`."""
        text = "".join(self._texts.of(self._path))
        cell = re.search(rf'<(mxCell|UserObject)\b[^>]*\bid="{re.escape(escape(old_id, _ESCAPED))}"[^>]*>', text)
        if cell is None:
            return False
        labelled = _labelled(cell.group(0), _LABEL_OF[cell.group(1)], escape(old_name, _ESCAPED), escape(new_name, _ESCAPED))
        if labelled is None:
            return False
        text = text[: cell.start()] + labelled + text[cell.end():]
        old_inside, new_inside = inside or (f"{old_id}/", f"{new_id}/")
        moved = _ids_moved(text, (escape(old_id, _ESCAPED), escape(new_id, _ESCAPED)), (escape(old_inside, _ESCAPED), escape(new_inside, _ESCAPED)))
        self._texts.write(self._path, moved.splitlines(keepends=True))
        return True


def _labelled(tag: str, attribute: str, old_name: str, new_name: str) -> str | None:
    """tag with new_name in place of the first whole word old_name its label attribute writes; none when it writes
    no such word. A label may write the name escaped once more, as a card drawn in HTML does."""
    label = re.search(rf'\b{attribute}="([^"]*)"', tag)
    if label is None:
        return None
    for old, new in ((old_name, new_name), (escape(old_name), escape(new_name))):
        named = re.compile(rf"(?<!\w){re.escape(old)}(?!\w)")
        if named.search(label.group(1)):
            written = named.sub(lambda _found: new, label.group(1), count=1)
            return tag[: label.start(1)] + written + tag[label.end(1):]
    return None


def _ids_moved(text: str, ids: tuple[str, str], inside: tuple[str, str]) -> str:
    """text with every attribute naming the first of ids naming the second, and every one naming an id that starts
    as the first of inside does starting as the second does instead."""
    (old_id, new_id), (old_inside, new_inside) = ids, inside
    naming = re.compile(rf'\b({"|".join(_NAMING_ATTRIBUTES)})="({re.escape(old_id)}|{re.escape(old_inside)}[^"]*)"')
    return naming.sub(lambda found: f'{found.group(1)}="{new_id if found.group(2) == old_id else new_inside + found.group(2)[len(old_inside):]}"', text)
