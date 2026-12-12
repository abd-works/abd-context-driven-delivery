"""RenamedAlone. A rename, as a drawing takes it when the model it drew last and the model as it is now differ in the
renamed node's name alone.

A render draws every cell of a model, and the merge onto the drawing reads every cell of it, though a rename changes
only the ids of the cells drawn for the node and for the nodes under it, and the words on the node's own: on this
repository's story map and thin slice, four renders and merges took 400 ms of each rename (card 2f5349326f11). So the
parts each drawing showed at its last render are kept with it (``PracticeFormats.drawn_parts``), and when the parts of
the model now are the same but for the rename, only the part of the model that holds the node is rendered
(``PracticeFormats.part_drawn``), and its cells' ids and words are written over those the drawing holds
(*DrawnIds* ``cells_renamed``). Anything else the model changed, a name another node has too, or a cell the part does
not draw the way the drawing held it, and the whole model is rendered as before."""

from __future__ import annotations

from dataclasses import dataclass

from harness.graph.drawn_ids import CellKey, DrawnKeys
from harness.guidance.practice_formats import DrawnPart


@dataclass(frozen=True)
class RenamedAlone:
    """The rename of the node at the path was to the path now, the one way two models a drawing draws differ."""

    was: str
    now: str

    @classmethod
    def between(cls, before: tuple[DrawnPart, ...], after: tuple[DrawnPart, ...], was: str, now: str) -> RenamedAlone | None:
        """The rename when after is before with the node at was renamed to now, and with no other part that has its old
        or its new name or the last part of either path, which a drawing may tell apart by their order; none when
        anything else differs."""
        if len(before) != len(after) or not was or not now:
            return None
        names, ends = set(), {was.rsplit("/", 1)[-1], now.rsplit("/", 1)[-1]}
        under = was + "/"
        for held, part in zip(before, after):
            if held.path == was:
                if part.path != now or part.shown != held.shown:
                    return None
                names.update((held.name, part.name))
            elif held.path.startswith(under):
                if part.path != now + held.path[len(was):] or part[1:] != held[1:]:
                    return None
            elif part != held:
                return None
        others = (part for part in after if part.path != now)
        if not names or any(part.name in names or part.path.rsplit("/", 1)[-1] in ends for part in others):
            return None
        return cls(was, now)

    def ids_of(self, before: DrawnKeys, part: DrawnKeys) -> dict[str, str] | None:
        """Each id the drawing's last render (before) gave a cell drawn for the node or a node under it, with the id the
        render of the part that holds them gives the cell drawn for the same nodes; none when one draws a cell for them
        the other does not, the part draws a cell for no node that the last render did not draw, or a new id is one
        another cell has."""
        held = self._cells_by_key(before.renamed(self.was, self.now).under(self.now))
        drawn = self._cells_by_key(part.under(self.now))
        known = set(before.ids)
        if not held or held.keys() != drawn.keys() or any(cell not in part.keys and cell not in known for cell in part.ids):
            return None
        ids = {cell: drawn[key] for key, cell in held.items() if drawn[key] != cell}
        return None if any(cell in known for cell in ids.values()) else ids

    def own_cells(self, part: DrawnKeys) -> list[str]:
        """The cells part draws for the renamed node itself, the ones its name may be written on."""
        return [cell for cell, key in part.keys.items() if self.now in key[:-1]]

    def keys_after(self, before: DrawnKeys, ids: dict[str, str]) -> DrawnKeys:
        """The ids and keys a whole render gives after the rename: before's, each cell of ids under its new id, each
        path under the new one."""
        renamed = before.renamed(self.was, self.now)
        return DrawnKeys(tuple(ids.get(cell, cell) for cell in renamed.ids), {ids.get(cell, cell): key for cell, key in renamed.keys.items()})

    def _cells_by_key(self, keys: DrawnKeys) -> dict[CellKey, str]:
        return {key: cell for cell, key in keys.keys.items()}
