"""DrawnAgain. A drawing drawn again from the model the graph holds, over the drawing as it is.

An edit that adds a node, or writes a fact a drawing shows on a node's cell, such as a class's stereotypes, changes
more of a drawing than one cell's label: the new node needs a cell of its own, placed among the others. A drawing is
drawn again instead, through the practice's formats, from the model the graph holds of the file the drawing is beside
(``PracticeFormats.drawn_for``), over the drawing as it is, so every cell a person placed, and every cell only the drawing
holds, stays where it was (*KeptDocument*). A whiteboard keeps its
title and the address it was published to, as the Render action saves it. The drawing is read from disk only while it
is drawn, then written and stamped (*RenderStamps*), with the practice and fidelity whose render it is when the edit
says (*RenderedBy*): the graph keeps no text or render of it, and a drawing changed by
hand since the graph wrote it is refused (*FileChangedOutside*) (CDR 0006).

A rename or a removal changes the ids the practice's adapter gives the cells of the node and of every node under it
(*DrawnIds*). Either keeps with its change the ids a render of the model gave before the graph took it, each keyed by the
paths of the nodes it draws (``ids``), since only those tell the node's cells from cells a person drew. A rename pairs
each with the id a render after it gives the cell drawn for the same nodes, the renamed node's path written as it is
now, and gives the drawing's cells their new ids before it is drawn again, so each stays where the person placed it
(``renamed``). A removal keeps only the ids of the cells drawn for the removed node and the nodes under it, and takes
those off the drawing, every other line as it was, with no render after it (``taken_out``)."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.drawio.drawio import UnreadableDrawio
from harness.graph.drawing_content import DrawingUnreadable
from harness.graph.drawn_ids import DrawnIds, DrawnKeys, DrawnPaths
from harness.graph.drawn_mark import DrawnMark, suffix_of
from harness.graph.file_lines import long_path
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.guidance.kept_document import ExistingFileUnreadable, KeptDocument
from harness.guidance.practice_formats import DrawnPart, PartDrawnWhole, RenderRequest
from harness.markdown.format import Format, SourceDocument
from harness.process.whole_path import whole_path
from harness.whiteboard import UnreadableBoard, Whiteboard

if TYPE_CHECKING:
    from harness.graph.render_stamps import RenderedBy, RenderStamps

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class DrawnBefore:
    """What a drawing drew before an edit, as the edit's change keeps it (``NodeChange.written_at``), read before the
    graph took the edit: the drawing and the file it is beside, each a path from the project's root, the ids the
    practice's adapter gave its cells then, each keyed by the paths of the nodes it draws (``DrawnAgain.ids``), the
    path the edited node had on the knowledge graph then, which a rename finds its cells' keys under, and the last
    change of the graph's Change Log then, whose paths the keys hold (at; none for a graph that keeps no Change Log, or
    a change kept before drawings kept it), and the name the drawing showed the edited node by then, which a rename
    drawn over the renamed node's cells alone undoes on the parts the model shows now to tell they are the parts the
    drawing drew (name; empty when it was not found so, *DrawnAgain* ``renamed``).

    The drawing is drawn after the edit's answer, on a thread that may take the Change Log's turn only once the next
    edit is taken, so the graph it draws may hold later edits too. The keys are brought to the graph's now through every
    change the log kept after at (``drawn_now``), so each cell is paired with the node it drew whatever renamed or moved
    it since (card 10b7e773313b)."""

    drawing: str
    file: str
    drawn: DrawnKeys
    path: str = ""
    at: int | None = None
    name: str = ""

    @property
    def ids(self) -> tuple[str, ...]:
        """The ids the render before the edit gave, in the order it wrote them."""
        return self.drawn.ids

    @property
    def draws_its_node(self) -> bool:
        """Whether the render before the edit drew a cell for the edited node or a node under it, rather than drawing it
        only inside another node's cell, as a UX drawing draws a control in its region's strip of actions."""
        return bool(self.drawn.under(self.path).ids)

    def said(self) -> dict[str, Any]:
        """This as a change keeps it."""
        at = {"at": self.at} if self.at is not None else {}
        name = {"name": self.name} if self.name else {}
        return {"drawing": self.drawing, "file": self.file, "path": self.path, **at, **name, **self.drawn.said()}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> DrawnBefore:
        """What a change keeps (``said``)."""
        at = said.get("at")
        return cls(str(said["drawing"]), str(said["file"]), DrawnKeys.from_said(said), str(said.get("path", "")), int(at) if at is not None else None, str(said.get("name", "")))

    def drawn_now(self, log: Any, now: str) -> DrawnKeys:
        """The keys a render of the graph now gives the cells drawn before the edit: each path where every change log
        kept after at, the edit's own and each later one, left its node, the log read once (*ChangeLog* ``changes_since``); with no at, the
        edited node's path, and every path under it, written under now, its path after the edit."""
        if self.at is None:
            return self.drawn.renamed(self.path, now)
        return self.drawn.moved(log.changes_since(self.at).path_of)

    def gone_now(self, log: Any) -> tuple[str, ...]:
        """The ids of the cells drawn before the edit for a node a change log kept after at removed (*DrawnKeys*
        ``gone``), which a render of the graph now no longer draws; none with no at."""
        return () if self.at is None else self.drawn.gone(log.changes_since(self.at).path_of)

    def of_its_node(self) -> DrawnBefore:
        """This with only the ids of the cells drawn for the edited node or a node under it (*DrawnKeys* ``under``): what
        a removal of it takes off the drawing, kept with the removal alone, since every other cell stays."""
        return replace(self, drawn=self.drawn.under(self.path))

    def of_its_edit(self) -> DrawnBefore:
        """This with only the ids of the cells an edit of the edited node draws again (*DrawnKeys* ``of_an_edit``): what
        a rename of it pairs with the cells a render after it draws, kept with the change alone."""
        return replace(self, drawn=self.drawn.of_an_edit(self.path))

    def again(self, stamps: RenderStamps, root: Path, format: Format) -> DrawnAgain:
        """The drawing, drawn again through the stamps kept of what the graph wrote in it, root the project's folder."""
        return DrawnAgain(stamps, root / self.drawing, format)

    def file_in(self, root: Path) -> Path:
        """The file the drawing is beside, in the project at root."""
        return root / self.file


class DrawnAgain:
    """*DrawnAgain* draws one drawing again, in its format, over the drawing as it is on disk. The drawing is read only
    while it is drawn, so a person's layout is kept, then written and stamped through *RenderStamps*, which keep nothing
    of it but its size, time and a hash of what was written (CDR 0006): what a person changed on it by hand since the graph
    wrote it stays on it (*DrawingMerge*), and where that is not known it is refused (*FileChangedOutside*)."""

    def __init__(self, stamps: RenderStamps, drawing: Path, format: Format, by: RenderedBy | None = None) -> None:
        self._stamps = stamps
        self._drawing = drawing
        self._format = format
        # The practice and fidelity whose render the drawing is, kept on its stamp; none keeps whose its stamp says.
        self._by = by

    def drawn(self, formats: Any, drawn: object, graph: Any, files: list[Path]) -> None:
        """Draw drawn, a model graph holds of files, the file the drawing is beside, over the drawing through formats,
        the practice's, keeping what only the drawing held. Nothing is rendered when the drawing is as the graph last
        wrote it and drew the parts drawn shows (the parts its *RenderStamp* keeps), since a render would write it as it
        is: a story added to the story map, which no increment delivers, changes nothing the thin slice shows (card
        1c8992500983); only the document it keeps is made the file as it is now (``_document_kept_current``). When only
        the parts under one part at the top of the model changed, that part alone is drawn over its own cells
        (``_part_drawn_alone``)."""
        held = self._held
        parts = formats.drawn_parts(drawn)
        if parts is not None and self._stamps.draws(self._drawing, held, parts):
            self._document_kept_current(held, files, parts)
            return
        if parts is not None and self._part_drawn_alone(formats, drawn, held, parts, files):
            return
        apart = self._rendered_apart(formats, drawn, graph, held, held)
        rendered = apart[0] if apart is not None else formats.render(self._asked(drawn, held))
        self._kept_onto(held, rendered, held, files, parts)

    def _document_kept_current(self, held: str, files: list[Path], parts: tuple[DrawnPart, ...]) -> None:
        """Write held, the drawing standing as the graph last drew it, with the document it keeps made the file it is
        drawn from (files) as it is now, when that changed, keeping on its stamp the parts it draws."""
        if self._documented(held, files) == held:
            return
        self._written(held, held, files)
        self._stamps.keep_parts(self._drawing, parts)

    def _part_drawn_alone(self, formats: Any, drawn: object, held: str, parts: tuple[DrawnPart, ...], files: list[Path]) -> bool:
        """Draw drawn by rendering alone the one part at the top of it whose parts differ from those the drawing's stamp
        keeps (*RenderStamps* ``top_changed``), when held, the drawing read once from disk, is as the graph last wrote it
        and the practice draws that part alone (``PracticeFormats.part_drawn_alone``): the part rendered over the drawing,
        each of its cells where the drawing had it, then written onto that part's own cells, the cells only the drawing
        held among them kept (*KeptDocument*), and put in where those cells were, every other character as it was, while
        it stands clear of the parts beside it (*DrawnIds* ``stands_clear``). Whether it could: a part that reads back as
        another (*PartDrawnWhole*), or whose cells the drawing does not hold so, and the whole model is drawn. A story
        added, moved or given another actor drew this repository's whole story map in each of its two drawings (card
        1c8992500983)."""
        top = self._stamps.top_changed(self._drawing, held, parts)
        alone = formats.part_drawn_alone(drawn, top) if top else None
        if alone is None:
            return False
        try:
            keys, rendered = self._rendered_alone(formats, alone, onto=held)
        except PartDrawnWhole:
            return False
        ids = DrawnIds(self._format)
        first = next((cell for cell in keys.ids if keys.keys.get(cell, ())[:-1] == (top,)), None)
        beside = ids.of_top_part(held, first, list(dict.fromkeys(part.path.split("/", 1)[0] for part in parts))) if first is not None else None
        if beside is None:
            return False
        part = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(ids.only(held, beside.own), str(rendered.content)).text
        text = ids.replaced(held, beside.own, part) if ids.stands_clear(held, part, beside, lambda cell: formats.read_back_by(self._format, cell)) else None
        if text is None:
            return False
        text = self._written(text, held, files)
        self._stamps.redrawn(self._drawing, held, text, rendered.placed)
        self._stamps.keep_parts(self._drawing, parts)
        return True

    def _rendered_apart(self, formats: Any, drawn: object, graph: Any, onto: str, held: str) -> tuple[Any, dict[str, Any]] | None:
        """drawn rendered onto onto, with the keys of the cells it said, while this thread lets go of the graph, when it
        draws the drawings waiting after edits' answers and formats render drawn apart from the graph (*WritesAfterAnswer*
        ``graph_let_go``), so the next edit is made meanwhile: a class diagram 44 arrows behind its model rendered 65 s
        while the next edit waited (card 31d9b81ec20e). None when it may not, or when the drawing no longer holds held, the
        text it held before, once the graph is taken back, so it is rendered again while the graph is held."""
        apart = formats.drawn_apart(drawn) if WritesAfterAnswer.draws_after_answers() else None
        if apart is None:
            return None
        with WritesAfterAnswer.graph_let_go(graph):
            with DrawnPaths.gathering() as said:
                rendered = apart.render(self._asked(drawn, onto))
        return (rendered, said) if self._held == held else None

    def _kept_onto(self, before: str, rendered: Any, held: str, files: list[Path], parts: tuple[DrawnPart, ...] | None = None, ids: dict[str, str] = {}) -> None:
        """Write rendered, a render of the model of files, onto before, the drawing as it is to be drawn over, keeping
        each cell a person placed where they placed it and what only the drawing held (*KeptDocument*); held is the
        drawing as it was read for this draw, parts the parts of the model rendered, kept on its stamp (*RenderStamp*),
        and ids the new id before gives each cell named again since held."""
        text = self._written(self._merged(before, rendered), held, files, ids)
        self._stamps.redrawn(self._drawing, before, text, rendered.placed, ids)
        self._stamps.keep_parts(self._drawing, parts)

    def _merged(self, before: str, rendered: Any) -> str:
        """rendered, a render of the model, as it is written onto before."""
        kept = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        if suffix_of(self._drawing) == Whiteboard.SUFFIX:
            kept = Whiteboard.titled_and_published_to(kept, self._drawing, Whiteboard.board_in(before, self._drawing))
        return kept

    def drawn_from_graph(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Draw the model graph holds of files, the file the drawing is beside, over the drawing; whether the graph held
        a model of them to draw."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        self.drawn(formats, drawn, graph, files)
        return True

    def before(self, formats: Any, graph: Any, file: Path, root: Path, path: str) -> DrawnBefore:
        """What the drawing draws of file, the file it is beside, before an edit the graph has yet to take of the node
        at path, each file's path from root, the project's folder (*DrawnBefore*): the cells of the part of the model
        that holds the node, rendered alone, with the name the drawing shows the node by (``_drawn_alone``), else of the
        whole model (``ids``). The whole story map and thin slice rendered before a story's rename, for their four
        drawings, took a third of the rename (card 1c8992500983)."""
        # The model is made once for both: made twice, it was 0.03 s of the rename of the class with the most arrows
        # (card 80a52d31028f).
        drawn = formats.drawn_for(self._format, graph, [file])
        alone = self._drawn_alone(formats, drawn, path)
        keys, name = alone if alone is not None else (self._ids_of(formats, drawn), "")
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), keys, path, graph.changes.last_position, name)

    def before_removal(self, formats: Any, graph: Any, file: Path, root: Path, path: str) -> DrawnBefore:
        """What the drawing draws of file before a removal the graph has yet to take of the node at path: only the cells
        drawn for that node and the nodes under it, all a removal takes off (*DrawnBefore* ``of_its_node``), found by
        rendering the part of the model that holds them alone (``_drawn_alone``); every cell of the whole model when
        they cannot be told so."""
        drawn = formats.drawn_for(self._format, graph, [file])
        alone = self._drawn_alone(formats, drawn, path)
        keys = alone[0].under(path) if alone is not None else self._ids_of(formats, drawn)
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), keys, path, graph.changes.last_position)

    def _drawn_alone(self, formats: Any, drawn: object | None, path: str) -> tuple[DrawnKeys, str] | None:
        """The ids a render of the part of drawn, the model the graph holds of a drawing's files, that holds the node at
        path gives its cells, with the name a drawing shows the node by (empty, with no cells, when it shows no part at
        path or under it); none when the practice draws no part alone, or another part has the name or the last part of
        the path of the node or one under it, which the render may tell apart by their order. The render of the whole
        map before a story's removal, for its four drawings, was half of the removal (card 2f5349326f11)."""
        parts = formats.drawn_parts(drawn) if drawn is not None else None
        if parts is None:
            return None
        own = [part for part in parts if _at_or_under(part.path, path)]
        if not own:
            return DrawnKeys(), ""
        named = {said for part in own for said in (part.name, part.path.rsplit("/", 1)[-1])}
        if any(not _at_or_under(part.path, path) and (part.name in named or part.path.rsplit("/", 1)[-1] in named) for part in parts):
            return None
        name = next((part.name for part in own if part.path == path), "")
        return self._rendered_alone(formats, formats.part_drawn(drawn, path))[0], name

    def ids(self, formats: Any, graph: Any, files: list[Path]) -> DrawnKeys:
        """The ids the practice's adapter gives the cells of the model graph holds of files, the file the drawing is
        beside, in the order it writes them, each keyed by the paths of the nodes it draws; none when graph holds no
        model of them. A practice that says the parts its drawings show, or whose render onto a drawing keeps what only
        the drawing holds, as UX's (``_over_drawing``), renders the model alone, onto no drawing; one that says none and
        draws over the drawing, as Clean Engineering's class diagrams, renders it onto the drawing as it is
        (``_held_as_it_is``), which keeps each card where it is and each arrow's route: drawn onto no drawing, a class
        diagram laid out every card and routed every arrow again, 35 to 44 s before a class was taken off
        tools-model.md, where onto the drawing it took 0.05 s (card 6c328cb97f39). The render is made only to say the
        ids (*DrawnPaths* ``saying_ids_only``), so an arrow the drawing does not hold yet is not routed before the edit
        is answered: on a class diagram 44 arrows behind its model that took 65 s (card 31d9b81ec20e)."""
        return self._ids_of(formats, formats.drawn_for(self._format, graph, files))

    def _ids_of(self, formats: Any, drawn: object | None) -> DrawnKeys:
        """``ids`` of drawn, the model the graph holds of the drawing's files; none when it holds none."""
        if drawn is None:
            return DrawnKeys()
        onto = self._held_as_it_is if _over_drawing(formats, formats.drawn_parts(drawn)) else ""
        with DrawnPaths.saying_ids_only():
            return self._rendered_alone(formats, drawn, onto=onto)[0]

    def renamed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore, now: str) -> bool:
        """Draw a rename of the node at the path it had before (before), at now since, over the drawing from the model
        graph now holds of files, rendered alone: each cell of the drawing keyed by an id the render before the rename
        gave first given the id this render gives the cell drawn for the same nodes, with every cell that names it (*DrawnIds*
        ``paired``), each cell the render before drew that this render no longer draws taken off (*DrawnIds*
        ``unpaired``), then the render written onto the drawing, each cell where the person placed it and what only the
        drawing held kept (*KeptDocument*); whether the graph held a model of files to draw.

        The ids are found by a render that only says them: a practice that says the parts its drawings show, or whose
        render onto a drawing keeps what only the drawing holds, as UX's (``_over_drawing``), renders the model alone,
        onto no drawing; one that says none and draws over the drawing, as Clean Engineering's class diagrams, renders it onto the
        drawing as it is, told the id the drawing gives each cell before the rename (*DrawnPaths* ``held``), so an adapter
        that asks keeps the renamed node's cells, and the arrows that join them, where they are too. The drawing written
        is then rendered onto the drawing with its cells given their new ids, never onto the drawing as it was, where
        the renamed node's cells still hold its old ids and the merge would keep them, its old name on them, as cells
        only the drawing held. Drawn onto no drawing, a class diagram laid out every card and routed every arrow again,
        46 to 50 s for a class renamed on tools-model.md (card 4dbe24d09be7)."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        on_disk, drawn_before = self._held, before.drawn_now(graph.changes, now)
        parts = formats.drawn_parts(drawn)
        if parts is None or not self._renamed_alone(formats, drawn, parts, on_disk, before, drawn_before, now, files):
            self._drawn_paired(formats, graph, drawn, on_disk, drawn_before, before.gone_now(graph.changes), files)
        return True

    def caught_up(self, formats: Any, graph: Any, files: list[Path], missed: list[DrawnBefore]) -> bool:
        """Draw the model graph now holds of files over the drawing once, for every change it missed, however many:
        each cell the drawing still shows as it was before one of them given the id this render gives the cell drawn for
        the same nodes, so it stays where the person placed it, and each cell of a node removed since taken off. missed
        is what the changes that gave cells other ids kept of the drawing before them, in the order made. The drawing
        shows none of those changes, so a cell is known by the first of them that names its id: a later one may give the
        same id to another node. Whether graph held a model of files to draw; a model with nothing left in it has only
        its cells taken off."""
        drawn, on_disk = formats.drawn_for(self._format, graph, files), self._held
        before, gone = _drawn_now_of(missed, graph.changes)
        if drawn is None:
            if gone:
                self._taken_off(gone, on_disk, files)
            return bool(gone)
        if before.ids:
            self._drawn_paired(formats, graph, drawn, on_disk, before, gone, files)
        else:
            self.drawn(formats, drawn, graph, files)
        return True

    def _drawn_paired(self, formats: Any, graph: Any, drawn: object, on_disk: str, before: DrawnKeys, gone: tuple[str, ...], files: list[Path]) -> None:
        """Draw drawn, the model of files, over the drawing, as read from disk (on_disk): each cell keyed in before, by
        the paths its nodes have now, given the id this render gives the cell drawn for the same nodes, and each it no
        longer draws, and each of gone, taken off (``renamed``)."""
        ids, parts = DrawnIds(self._format), formats.drawn_parts(drawn)
        over = _over_drawing(formats, parts)
        with DrawnPaths.held(before), _saying_ids_only(over):
            after, rendered = self._rendered_alone(formats, drawn, onto=on_disk if over else "")
        held = ids.taken_out(on_disk, [*ids.unpaired(before, after), *gone])
        paired = ids.paired(before, after)
        held = ids.rekeyed(held, paired)
        if over:
            after, rendered = self._rendered_alone(formats, drawn, onto=held, graph=graph)
        self._kept_onto(held, rendered, on_disk, files, parts, paired)

    def _renamed_alone(self, formats: Any, drawn: object, parts: tuple[DrawnPart, ...], on_disk: str, before: DrawnBefore, drawn_before: DrawnKeys, now: str, files: list[Path]) -> bool:
        """Draw a rename of the node at before's path to now over the cells of that node and of the nodes under it
        alone, rendering only the part of drawn that holds it, when the drawing, read once from disk (on_disk), is as the
        graph last wrote it and drew parts with the rename undone (the parts its *RenderStamp* keeps): the cells drawn before (drawn_before,
        keyed by the paths now) given the ids the part's render gives the cells drawn for the same nodes, and the renamed
        node's own cells its words, every other character as it was (*DrawnIds* ``cells_renamed``); a drawing that
        shows the node nowhere is left as it is. Whether it could: anything else the model changed since, a name
        another part has too, or a cell the part draws that the drawing did not, and the whole model is drawn. Drawn
        whole, a story's rename on this repository's story map and thin slice took 1 s (card 1c8992500983)."""
        if not any(part.path == now for part in parts):
            return not before.name and self._stamps.draws(self._drawing, on_disk, parts)
        if not before.name or _named_alike(parts, before.path, now, before.name):
            return False
        if not self._stamps.draws(self._drawing, on_disk, _parts_before_rename(parts, before.path, now, before.name)):
            return False
        part, rendered = self._rendered_alone(formats, formats.part_drawn(drawn, now))
        renamed = _ids_renamed(drawn_before, part, now, on_disk)
        if renamed is None:
            return False
        ids = DrawnIds(self._format)
        text = ids.cells_renamed(on_disk, renamed, ids.said_on(str(rendered.content), [cell for cell, key in part.keys.items() if now in key[:-1]]))
        if text is None:
            return False
        text = self._written(text, on_disk, files, renamed)
        self._stamps.redrawn(self._drawing, text, text, None, renamed)
        self._stamps.keep_parts(self._drawing, parts)
        return True

    def removed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore) -> bool:
        """Draw a removal of a node the drawing drew no cell of its own for (before, *DrawnBefore* ``draws_its_node``),
        such as a control drawn in its region's strip of actions, over the drawing from the model graph now holds of
        files: the cells that drew it drawn again without it, each cell given the id the render before gave the cell
        drawn for the same nodes (``renamed``, the node's path unchanged); whether the graph held a model of files to
        draw. A node with cells of its own is taken off with no render (``taken_out``)."""
        if before.draws_its_node:
            self.taken_out(before, files)
            return True
        return self.renamed(formats, graph, files, before, before.path)

    def taken_out(self, removed: DrawnBefore, files: list[Path]) -> None:
        """Take a removal off the drawing of files: each cell the render before it drew for the removed node or a node
        under it (removed, *DrawnBefore* ``of_its_node``), each cell drawn inside one and each arrow that joins one, every
        other line as it was, and the document it keeps made the file as it is now. Nothing is rendered after the
        removal, since the cells it takes off are known by their paths. The
        parts the drawing draws are then known but for the part at the top of the model the removal was under, so the
        next edit inside that part draws it alone (*RenderStamps* ``tops_without``)."""
        held = self._held
        tops = self._stamps.tops_without(self._drawing, removed.path)
        if self._taken_off(removed.of_its_node().ids, held, files) != held:
            # A drawing that drew none of the removal's cells still draws what it drew.
            self._stamps.keep_tops(self._drawing, tops)

    def _taken_off(self, cells: tuple[str, ...], held: str, files: list[Path]) -> str:
        """The drawing of files written with cells taken off held, the drawing as it was read for this draw; held, with
        no cell taken off when held shows none of them: taking nothing off is no draw of the model, so it cannot tell a
        person's drawing for a tool's, and it is not stamped or marked as one. The document the drawing keeps is still
        made the file as it is now (``_documented``) when the drawing is as a tool last drew it, so the next merge of a
        hand edit reads the text the file holds."""
        taken = DrawnIds(self._format).taken_out(held, cells)
        if taken == held:
            if self._documented(held, files) != held and not self._stamps.changed_by_hand(self._drawing):
                self._written(held, held, files)
            return held
        text = self._written(taken, held, files)
        self._stamps.redrawn(self._drawing, held, text, None)
        return text

    def _rendered_alone(self, formats: Any, drawn: object, onto: str = "", graph: Any = None) -> tuple[DrawnKeys, Any]:
        """drawn rendered by itself onto onto, a drawing, onto no drawing when it is empty, and the ids it gives its
        cells, each keyed by the paths of the nodes it draws; with graph, with the graph let go while it renders when it
        may be (``_rendered_apart``)."""
        apart = self._rendered_apart(formats, drawn, graph, onto, self._held) if graph is not None else None
        if apart is not None:
            rendered, keys = apart
        else:
            with DrawnPaths.gathering() as keys:
                rendered = formats.render(self._asked(drawn, onto))
        return DrawnIds(self._format).keyed(str(rendered.content), keys), rendered

    def _asked(self, drawn: object, onto: str) -> RenderRequest:
        """The render of drawn onto onto, the drawing's text, in the folder the drawing is in: an adapter writes each
        cell's link as a path from it, and draws no link when no folder is named, so a render that names none takes
        every link off the drawing (card 300fb6bcbc31)."""
        return RenderRequest(self._format, previous=onto, drawn=drawn, folder=str(self._drawing.parent))

    @property
    def _held(self) -> str:
        """The drawing as it is to be drawn over, read for this draw alone (*RenderStamps* ``read``): as it is on disk, with
        what a person changed on it as a tool last drew it; refused when they changed it and that text is not kept
        (*FileChangedOutside*)."""
        return self._stamps.read(self._drawing)

    @property
    def _held_as_it_is(self) -> str:
        """The drawing as the file holds it now, a hand edit included: what the cells before an edit are found on,
        which writes nothing."""
        return self._stamps.as_it_is(self._drawing)

    def _written(self, text: str, held: str, files: list[Path], ids: dict[str, str] = {}) -> str:
        """Write text as the drawing, the document it keeps made the file it is drawn from (files) as it is now
        (``_documented``), when it differs from held, the drawing as it was read for this draw, or the drawing holds what
        a person changed, which is put onto it, ids giving each cell named again since held its new id; stamp the drawing
        as it is otherwise, so a hand edit made after this draw is told from it. The text written, before what a person
        changed is put onto it."""
        text = self._documented(text, files)
        if DrawnMark(text).unmarked != DrawnMark(held).unmarked or self._stamps.holds_changes_by_hand(self._drawing):
            self._stamps.write(self._drawing, text, self._by, held, ids)
        elif text:
            self._stamps.stamp(self._drawing, held, self._by)
        return text

    def _documented(self, text: str, files: list[Path]) -> str:
        """text, the drawing, keeping as the document it was drawn from the file it is drawn from, files, as that file
        holds it now (*KeptDocument* ``with_document``): every edit's draw keeps the document current, where it kept the
        one the last whole render read (card 76b4ee2bb43f). text as it is when files is not one document that is there."""
        document = _source_document(files)
        return text if document is None else KeptDocument(self._format, path=self._drawing).with_document(text, document)

    def claimed(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Take the drawing for a tool's draw, stamping and marking it as one, when the stamps take it for a hand edit, it
        carries no mark, and a draw of the model graph holds of files, the file the drawing is beside, writes it as it
        is; whether it was taken. Called before an edit the graph has yet to take, while the model is still the one the
        drawing was drawn from: a drawing drawn before tools marked their draws, brought back by git, was read as a
        person's edit, and the merge kept its old cards over the model's (card e2a3eca59432). A drawing is rendered for
        this once for each text it holds (*RenderStamps* ``first_compared``)."""
        if not self._stamps.changed_by_hand(self._drawing):
            return False
        on_disk = self._held_as_it_is
        if DrawnMark(on_disk).carries_a_mark or not self._stamps.first_compared(self._drawing, on_disk):
            return False
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        try:
            drawn_now = self._documented(self._merged(on_disk, formats.render(self._asked(drawn, on_disk))), files)
        except (ExistingFileUnreadable, DrawingUnreadable, UnreadableDrawio, UnreadableBoard) as unread:
            # A drawing no tool could have drawn stays a hand edit, so the draw after the edit is refused and told.
            _LOGGER.warning("%s was not compared with its model's draw: %s", self._drawing, unread)
            return False
        if not DrawnMark(on_disk).draws_as(drawn_now):
            return False
        self._stamps.stamp(self._drawing, on_disk, self._by)
        return True


def _source_document(files: list[Path]) -> SourceDocument | None:
    """The document a drawing of files keeps, as a whole render keeps it: the one file's text, in its format; none for
    several files, for code, which a render keeps no document of, and for a file that is not there."""
    if len(files) != 1:
        return None
    file = long_path(files[0])
    format = Format.from_extension(file.suffix)
    if format.is_code or not file.is_file():
        return None
    return SourceDocument(format, file.read_text(encoding="utf-8"))


def _drawn_now_of(missed: list[DrawnBefore], log: Any) -> tuple[DrawnKeys, tuple[str, ...]]:
    """The cells a drawing that missed every change of missed still shows, each keyed by the paths its nodes have now,
    and the ids of those drawn for a node removed since: each cell as the first of missed to name its id has it."""
    ids: dict[str, None] = {}
    keys, gone = {}, []
    for before in missed:
        new = tuple(cell for cell in before.ids if cell not in ids)
        if not new:
            continue
        ids.update(dict.fromkeys(new))
        first = replace(before, drawn=DrawnKeys(new, {cell: key for cell in new if (key := before.drawn.keys.get(cell)) is not None}))
        keys.update(first.drawn_now(log, first.path).keys)
        gone.extend(first.gone_now(log))
    return DrawnKeys(tuple(ids), keys), tuple(gone)


def _at_or_under(path: str, node: str) -> bool:
    """Whether path is node's path or the path of a node under it."""
    return path == node or path.startswith(f"{node}/")


def _parts_before_rename(parts: tuple[DrawnPart, ...], was: str, now: str, name: str) -> tuple[DrawnPart, ...]:
    """parts, a model's as a drawing shows them once the node at was is renamed to now, as they were before: each path
    at now or under it written under was, and the node itself showing name."""
    def undone(part: DrawnPart) -> DrawnPart:
        if not _at_or_under(part.path, now):
            return part
        return part._replace(path=was + part.path[len(now):], name=name if part.path == now else part.name)
    return tuple(undone(part) for part in parts)


def _named_alike(parts: tuple[DrawnPart, ...], was: str, now: str, name: str) -> bool:
    """Whether a part of parts other than the one at now has the renamed node's old or new name, or a path ending as was
    or now does, which a drawing may tell apart from it by their order alone."""
    names = {name, *(part.name for part in parts if part.path == now)}
    ends = {was.rsplit("/", 1)[-1], now.rsplit("/", 1)[-1]}
    return any(part.path != now and (part.name in names or part.path.rsplit("/", 1)[-1] in ends) for part in parts)


def _ids_renamed(before: DrawnKeys, part: DrawnKeys, now: str, on_disk: str) -> dict[str, str] | None:
    """Each id the render before the rename gave a cell drawn for the renamed node or a node under it (before, keyed by
    the paths now), with the id part, a render of the part that holds them after the rename, gives the cell drawn for
    the same nodes; none when one draws a cell for them the other does not, part draws a cell for no node that before
    did not draw, or a new id is one the drawing (on_disk) names already."""
    held = {key: cell for cell, key in before.under(now).keys.items()}
    drawn = {key: cell for cell, key in part.under(now).keys.items()}
    known = set(before.ids)
    if not held or held.keys() != drawn.keys() or any(cell not in part.keys and cell not in known for cell in part.ids):
        return None
    renamed = {cell: drawn[key] for key, cell in held.items() if drawn[key] != cell}
    return None if any(f'"{cell}"' in on_disk for cell in renamed.values()) else renamed


def _over_drawing(formats: Any, parts: tuple[DrawnPart, ...] | None) -> bool:
    """Whether a drawing of formats, a practice's, whose model shows parts, is drawn again after an edit onto the drawing
    as it is: when the practice says no parts its drawings show and its adapter finds each cell a person placed by the id
    the drawing gives it (``PracticeFormats.draws_over_drawing``). A UX map drawn onto the drawing kept each region,
    control and transition under its old name beside the new (card 7d05ab79fe6c)."""
    return parts is None and formats.draws_over_drawing


@contextmanager
def _saying_ids_only(only: bool) -> Iterator[None]:
    """Say, while the block runs, that each render is made only for its ids (*DrawnPaths* ``saying_ids_only``) when
    only says so; nothing otherwise."""
    if not only:
        yield
        return
    with DrawnPaths.saying_ids_only():
        yield


def _relative(path: Path, root: Path) -> str:
    return whole_path(path).relative_to(whole_path(root)).as_posix()
