"""DrawnAgain. A drawing drawn again from the model the graph holds, over the drawing as it is.

An edit that adds a node, or writes a fact a drawing shows on a node's cell, such as a class's stereotypes, changes
more of a drawing than one cell's label: the new node needs a cell of its own, placed among the others. A drawing is
drawn again instead, through the practice's formats, from the model the graph holds of the file the drawing is beside
(``PracticeFormats.drawn_for``), over the drawing as it is, so every cell a person placed, and every cell only the drawing
holds, stays where it was (*KeptDocument*). A whiteboard keeps its
title and the address it was published to, as the Render action saves it. The drawing is written through the text the
graph keeps of it, so a drawing changed by hand is refused (*FileChangedOutside*).

A rename or a removal changes the ids the practice's adapter gives the cells of the node and of every node under it
(*DrawnIds*). Either keeps with its change the ids a render of the model gave before the graph took it, each keyed by the
paths of the nodes it draws (``ids``), since only those tell the node's cells from cells a person drew. A rename pairs
each with the id a render after it gives the cell drawn for the same nodes, the renamed node's path written as it is
now, and gives the drawing's cells their new ids before it is drawn again, so each stays where the person placed it
(``renamed``). A removal keeps only the ids of the cells drawn for the removed node and the nodes under it, and takes
those off the drawing, every other line as it was, with no render after it (``taken_out``)."""

from __future__ import annotations

import threading
import weakref
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.drawn_ids import PAGE_CELLS, DrawnIds, DrawnKeys, DrawnPaths
from harness.graph.file_texts import FileChangedOutside
from harness.graph.renamed_alone import RenamedAlone
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import DrawnPart, PartDrawnWhole, RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

_WHITEBOARD = "whiteboard"


@dataclass(frozen=True)
class DrawnBefore:
    """What a drawing drew before an edit, as the edit's change keeps it (``NodeChange.written_at``), read before the
    graph took the edit: the drawing and the file it is beside, each a path from the project's root, the ids the
    practice's adapter gave its cells then, each keyed by the paths of the nodes it draws (``DrawnAgain.ids``), the
    path the edited node had on the knowledge graph then, which a rename finds its cells' keys under, and the last
    change of the graph's Change Log then, whose paths the keys hold (at; none for a graph that keeps no Change Log, or
    a change kept before drawings kept it).

    The drawing is drawn after the edit's answer, on a thread that may take the Change Log's turn only once the next
    edit is taken, so the graph it draws may hold later edits too. The keys are brought to the graph's now through every
    change the log kept after at (``drawn_now``), so each cell is paired with the node it drew whatever renamed or moved
    it since (card 10b7e773313b)."""

    drawing: str
    file: str
    drawn: DrawnKeys
    path: str = ""
    at: int | None = None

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
        return {"drawing": self.drawing, "file": self.file, "path": self.path, **at, **self.drawn.said()}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> DrawnBefore:
        """What a change keeps (``said``)."""
        at = said.get("at")
        return cls(str(said["drawing"]), str(said["file"]), DrawnKeys.from_said(said), str(said.get("path", "")), int(at) if at is not None else None)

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

    def drawn_past(self, drawn: DrawnKeys, at: int) -> DrawnBefore:
        """This with drawn, keys of a render made once the graph took the edit and every change up to at: the drawing
        drew the edit already, so no cell of drawn is the edited node's as it was (path empty)."""
        return replace(self, drawn=drawn, at=at, path="")

    def of_its_node(self) -> DrawnBefore:
        """This with only the ids of the cells drawn for the edited node or a node under it (*DrawnKeys* ``under``): what
        a removal of it takes off the drawing, kept with the removal alone, since every other cell stays."""
        return replace(self, drawn=self.drawn.under(self.path))

    def of_its_edit(self) -> DrawnBefore:
        """This with only the ids of the cells an edit of the edited node draws again (*DrawnKeys* ``of_an_edit``): what
        a rename of it pairs with the cells a render after it draws, kept with the change alone."""
        return replace(self, drawn=self.drawn.of_an_edit(self.path))

    def again(self, texts: FileTexts, root: Path, format: Format) -> DrawnAgain:
        """The drawing, drawn again over the text texts keeps of it, root the project's folder."""
        return DrawnAgain(texts, root / self.drawing, format)

    def file_in(self, root: Path) -> Path:
        """The file the drawing is beside, in the project at root."""
        return root / self.file


@dataclass(frozen=True)
class RenderKept:
    """The last render of one drawing: the ids it gave its cells, none when it was made over the drawing, whose cells may
    keep ids a render alone does not give; the parts of the model it drew as a drawing shows them, none when the practice
    says none (``PracticeFormats.drawn_parts``); the drawing as it was written from it, or what it rendered when it was
    made for its ids alone; and how many changes the graph had counted and which change of its Change Log it held
    then."""

    keys: DrawnKeys | None
    parts: tuple[DrawnPart, ...] | None = None
    written: str | None = None
    rendered: Any = None
    changes: tuple[int, int] = (0, 0)
    # The cells it drew over the drawing, each keyed by the nodes it draws (*CellsDrawn*), none when it was made for its
    # ids alone or wrote a rename over the drawing's cells.
    cells: CellsDrawn | None = None


class CellsDrawn:
    """The cells a render drew over a drawing, each keyed by the nodes it draws, as its adapter said while it drew them:
    worked out from what it said only when a part of the drawing is first drawn again alone, so a render that no edit of
    one part follows pays nothing for them."""

    def __init__(self, format: Format, rendered: str = "", said: dict[str, Any] | None = None, keys: DrawnKeys | None = None) -> None:
        self._format = format
        self._rendered = rendered
        self._said = said or {}
        self._keys = keys

    @property
    def keys(self) -> DrawnKeys:
        if self._keys is None:
            self._keys = DrawnIds(self._format).keyed(self._rendered, self._said)
            self._rendered, self._said = "", {}
        return self._keys

    def with_part(self, before: DrawnKeys, after: DrawnKeys) -> CellsDrawn:
        """These cells once a part of the drawing, which before keyed, was drawn again alone as after keys it."""
        return CellsDrawn(self._format, keys=self.keys.with_part(before, after))


class RendersKept:
    """The last render of each drawing (*RenderKept*). The render before an edit, made only for its
    ids, is the render after the edit before it while the graph has changed in nothing since, so it is taken from here:
    a rename of a story on this repository's story map rendered each of its four drawings twice, before the edit and
    after it, and the renders before it took about a third of the rename (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._kept: dict[tuple[str, str, tuple[str, ...]], RenderKept] = {}
        self._guard = threading.Lock()

    def keys_of(self, drawing: Path, format: Format, files: list[Path], graph: Any) -> DrawnKeys | None:
        """The ids the last render of drawing in format from files gave, when graph has changed in nothing since it."""
        kept = self.last(drawing, format, files)
        return kept.keys if kept is not None and kept.changes == _changes_of(graph) else None

    def drawn_over(self, drawing: Path, format: Format, held: str) -> RenderKept | None:
        """The render of drawing in format that wrote held, which drawing holds now, when it was drawn over the drawing
        by a practice that says no parts its drawings show, as Clean Engineering's class diagrams, so the ids of its
        cells (*RenderKept* ``cells``) are the ones a render over the drawing gives (*DrawnAgain* ``ids``), keyed by the
        paths the graph held when it was rendered (*RenderKept* ``changes``); whatever the graph took since, since they
        say what the drawing holds. None otherwise: a class diagram 44 arrows behind its model routed every one of them
        to find its ids before a rename (card 31d9b81ec20e)."""
        with self._guard:
            drawn = [kept for key, kept in self._kept.items() if key[:2] == (str(drawing), format.name) and kept.written == held]
        return next((kept for kept in drawn if kept.parts is None and kept.cells is not None), None)

    def last(self, drawing: Path, format: Format, files: list[Path]) -> RenderKept | None:
        """The last render of drawing in format from files, whatever the graph took since."""
        with self._guard:
            return self._kept.get(_render_key(drawing, format, files))

    def taken_out(self, drawing: Path, format: Format, held: str, text: str, removed: DrawnBefore) -> None:
        """Keep, as the last render of drawing in format that wrote held, the drawing as text, once the removal removed
        took its node's cells off it: that render's parts but the removed node's and those under it, its cells but those
        removed took off."""
        with self._guard:
            for key, kept in list(self._kept.items()):
                if key[:2] != (str(drawing), format.name) or kept.written != held or kept.cells is None:
                    continue
                parts = tuple(part for part in kept.parts if not _at_or_under(part.path, removed.path)) if kept.parts is not None else None
                self._kept[key] = replace(kept, parts=parts, written=text, cells=kept.cells.with_part(removed.drawn, DrawnKeys()))

    def keep(self, drawing: Path, format: Format, files: list[Path], render: RenderKept) -> None:
        """Keep render as the last one of drawing in format from files, made on the graph as it was when render's
        changes were counted (*RenderKept* ``changes``)."""
        with self._guard:
            self._kept[_render_key(drawing, format, files)] = render


# The renders kept for each graph, as long as the graph is held.
_RENDERS_KEPT: weakref.WeakKeyDictionary[Any, RendersKept] = weakref.WeakKeyDictionary()
_RENDERS_KEPT_GUARD = threading.Lock()


def renders_kept(graph: Any) -> RendersKept:
    """The renders kept for graph."""
    with _RENDERS_KEPT_GUARD:
        kept = _RENDERS_KEPT.get(graph)
        if kept is None:
            kept = _RENDERS_KEPT[graph] = RendersKept()
        return kept


def _render_key(drawing: Path, format: Format, files: list[Path]) -> tuple[str, str, tuple[str, ...]]:
    return str(drawing), format.name, tuple(str(file) for file in files)


def _changes_of(graph: Any) -> tuple[int, int]:
    """How many changes graph counted, and the last change of its Change Log: the same pair later says it holds what it
    held, a node edit counting in both."""
    return graph.build.revision, graph.changes.last_position


class DrawnAgain:
    """*DrawnAgain* draws one drawing again, in its format, over the text the graph keeps of it."""

    def __init__(self, texts: FileTexts, drawing: Path, format: Format) -> None:
        self._texts = texts
        self._drawing = drawing
        self._format = format

    def drawn(self, formats: Any, drawn: object, graph: Any, files: list[Path]) -> None:
        """Draw drawn, the model graph holds of files, the file the drawing is beside, over the drawing through formats,
        the practice's, keeping what only the drawing held; nothing is rendered when the drawing already stands as drawn
        draws it (``_stands_as_drawn``)."""
        parts = formats.drawn_parts(drawn)
        if self._stands_as_drawn(graph, files, parts) or self._part_drawn_alone(formats, drawn, graph, files, parts):
            return
        # Counted before the render, which may let go of the graph while the next edit is made (``_rendered_apart``).
        drawn_at = _changes_of(graph)
        held = self._held
        apart = self._rendered_apart(formats, drawn, graph, held, held)
        if apart is not None:
            rendered, said = apart
        else:
            with DrawnPaths.gathering() as said:
                rendered = formats.render(RenderRequest(self._format, previous=held, drawn=drawn))
        written = self._kept_onto(held, rendered)
        self._keep(graph, files, RenderKept(None, parts, written, cells=CellsDrawn(self._format, str(rendered.content), said)), drawn_at)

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
                rendered = apart.render(RenderRequest(self._format, previous=onto, drawn=drawn))
        return (rendered, said) if self._held == held else None

    def _part_drawn_alone(self, formats: Any, drawn: object, graph: Any, files: list[Path], parts: tuple[DrawnPart, ...] | None) -> bool:
        """Draw drawn by rendering alone the one part at the top of it that differs from what the last render drew, when
        the drawing is as that render wrote it and the practice draws that part alone (``PracticeFormats.part_drawn_alone``):
        the part rendered over the cells that render drew for it, the cells only the drawing held among them kept
        (*KeptDocument*), then put in where those cells were, every other character of the drawing as it was, while
        they stand clear of the parts beside them (``_stands_clear``); whether it could. A story added,
        moved or given another actor drew this repository's whole story map, about 120 ms a drawing, where its epic
        alone takes a tenth of that (card 2f5349326f11)."""
        last = renders_kept(graph).last(self._drawing, self._format, files) if parts is not None else None
        if last is None or last.cells is None or last.parts is None or last.written is None:
            return False
        top = _top_part_changed(last.parts, parts)
        alone = formats.part_drawn_alone(drawn, top) if top else None
        held = self._held
        if alone is None or held != last.written:
            return False
        keys = last.cells.keys
        before = keys.under(top)
        if not before.ids:
            return False
        ids = DrawnIds(self._format)
        own = ids.only(held, before.ids)
        try:
            with DrawnPaths.gathering() as said:
                rendered = formats.render(RenderRequest(self._format, previous=own, drawn=alone))
        except PartDrawnWhole:
            return False
        part = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(own, str(rendered.content)).text
        text = ids.replaced(held, before.ids, part) if _stands_clear(ids, held, part, keys, before, [each for each, _parts in _by_top_part(parts)], top) else None
        if text is None:
            return False
        self._written(text)
        self._keep(graph, files, RenderKept(None, parts, text, cells=last.cells.with_part(before, ids.keyed(str(rendered.content), said))))
        return True

    def _stands_as_drawn(self, graph: Any, files: list[Path], parts: tuple[DrawnPart, ...] | None) -> bool:
        """Whether the drawing is as its last render wrote it, and that render drew the same parts, so drawing them again
        would write the same text: a story added to the story map, which no increment delivers yet, changed nothing the
        thin slice shows, and each of its two drawings was drawn whole for it (card 2f5349326f11)."""
        last = renders_kept(graph).last(self._drawing, self._format, files) if parts is not None else None
        if last is None or last.parts != parts or not self._is_as_written(last):
            return False
        self._keep(graph, files, last)
        return True

    def _is_as_written(self, last: RenderKept) -> bool:
        """Whether the drawing is as last, its last render, wrote it, or would write it now when it was made for its ids
        alone."""
        held = self._held
        return held == (last.written if last.rendered is None else self._merged(held, last.rendered))

    def _kept_onto(self, before: str, rendered: Any) -> str:
        """Write rendered, a render of the model, onto before, the drawing as it is to be drawn over, keeping each cell
        a person placed where they placed it and what only the drawing held (*KeptDocument*); answer the drawing as
        written."""
        kept = self._merged(before, rendered)
        self._written(kept)
        return kept

    def _merged(self, before: str, rendered: Any) -> str:
        """rendered, a render of the model, as it is written onto before."""
        kept = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        if self._format.name == _WHITEBOARD:
            kept = Whiteboard.published_to(Whiteboard.titled_for(kept, self._drawing), Whiteboard.board_in(before, self._drawing))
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
        at path, each file's path from root, the project's folder (*DrawnBefore*)."""
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), self.ids(formats, graph, [file]), path, graph.changes.last_position)

    def before_removal(self, formats: Any, graph: Any, file: Path, root: Path, path: str) -> DrawnBefore:
        """What the drawing draws of file before a removal the graph has yet to take of the node at path: only the cells
        drawn for that node and the nodes under it, all a removal takes off (*DrawnBefore* ``of_its_node``), found by
        rendering the part of the model that holds them alone (``_ids_alone``); as before any other edit (``before``) when
        they cannot be told so."""
        keys = self._ids_alone(formats, graph, [file], path)
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), keys, path, graph.changes.last_position) if keys is not None else self.before(formats, graph, file, root, path)

    def _ids_alone(self, formats: Any, graph: Any, files: list[Path], path: str) -> DrawnKeys | None:
        """The ids a render of the model graph holds of files gives the cells of the node at path and of the nodes under
        it, with only the part that holds them rendered; none when the practice draws no part alone, or another part has
        the name or the last part of the path of one of them, which the render may tell apart by their order. The render
        of the whole map before a story's removal, for its four drawings, was half of the removal (card 2f5349326f11)."""
        kept = renders_kept(graph).keys_of(self._drawing, self._format, files, graph)
        if kept is not None:
            return kept.under(path)
        drawn = formats.drawn_for(self._format, graph, files)
        parts = formats.drawn_parts(drawn) if drawn is not None else None
        if parts is None:
            return None
        own = [part for part in parts if part.path == path or part.path.startswith(f"{path}/")]
        if not own:
            return DrawnKeys()
        named = {said for part in own for said in (part.name, part.path.rsplit("/", 1)[-1])}
        ours = {part.path for part in own}
        if any(part.path not in ours and (part.name in named or part.path.rsplit("/", 1)[-1] in named) for part in parts):
            return None
        return self._rendered_alone(formats, formats.part_drawn(drawn, path))[0].under(path)

    def ids(self, formats: Any, graph: Any, files: list[Path]) -> DrawnKeys:
        """The ids the practice's adapter gives the cells of the model graph holds of files, the file the drawing is
        beside, in the order it writes them, each keyed by the paths of the nodes it draws; none when graph holds no
        model of them. The last render's, when graph has changed in nothing since (*RendersKept*). A practice that says
        the parts its drawings show, or whose render onto a drawing keeps what only the drawing holds, as UX's
        (``_over_drawing``), renders the model alone, onto no drawing; one that says none and draws over the drawing, as
        Clean Engineering's class diagrams, renders it onto the drawing as it is (``_held_as_it_is``), which keeps each card where it is and
        each arrow's route: drawn onto no drawing, a class diagram laid out every card and routed every arrow again, 35 to
        44 s before a class was taken off tools-model.md, where onto the drawing it took 0.05 s (card 6c328cb97f39).
        For a practice that says no parts, the cells the last render wrote over the drawing, while the drawing is as it
        wrote it (*RendersKept* ``drawn_over``), keyed by the paths the graph holds now (``_keys_now``); else the render
        is made only to say the ids (*DrawnPaths*
        ``saying_ids_only``), so an arrow the drawing does not hold yet is not routed before the edit is answered: on a
        class diagram 44 arrows behind its model that took 65 s (card 31d9b81ec20e)."""
        kept = renders_kept(graph).keys_of(self._drawing, self._format, files, graph)
        if kept is not None:
            return kept
        over = renders_kept(graph).drawn_over(self._drawing, self._format, self._held_as_it_is)
        if over is not None:
            return self._keys_now(over, graph)
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return DrawnKeys()
        parts = formats.drawn_parts(drawn)
        with DrawnPaths.saying_ids_only():
            keys, rendered = self._rendered_alone(formats, drawn, onto=self._held_as_it_is if _over_drawing(formats, parts) else "")
        self._keep(graph, files, RenderKept(keys, parts, rendered=rendered))
        return keys

    def renamed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore, now: str) -> bool:
        """Draw a rename of the node at the path it had before (before), at now since, over the drawing from the model
        graph now holds of files, rendered alone: each cell of the drawing keyed by an id the render before the rename
        gave first given the id this render gives the cell drawn for the same nodes, with every cell that names it (*DrawnIds*
        ``paired``), each cell the render before drew for no node that this render no longer draws taken off (*DrawnIds*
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
        before = self._as_drawn_now(before, graph)
        parts = formats.drawn_parts(drawn)
        if self._stands_as_drawn(graph, files, parts) or self._renamed_alone(formats, drawn, graph, files, before.path, now):
            return True
        # Counted before the renders, the last of which may let go of the graph while the next edit is made.
        drawn_at = _changes_of(graph)
        ids, drawn_before = DrawnIds(self._format), before.drawn_now(graph.changes, now)
        over = _over_drawing(formats, parts)
        with DrawnPaths.held(drawn_before), _saying_ids_only(over):
            after, rendered = self._rendered_alone(formats, drawn, onto=self._held if over else "")
        held = ids.taken_out(self._held, [*ids.unpaired(drawn_before, after), *before.gone_now(graph.changes)])
        held = ids.rekeyed(held, ids.paired(drawn_before, after))
        if over:
            after, rendered = self._rendered_alone(formats, drawn, onto=held, graph=graph)
        written = self._kept_onto(held, rendered)
        self._keep(graph, files, RenderKept(after, parts, written, cells=CellsDrawn(self._format, keys=after)), drawn_at)
        return True

    def _renamed_alone(self, formats: Any, drawn: object, graph: Any, files: list[Path], was: str, now: str) -> bool:
        """Draw a rename of the node at was to now by writing over only the cells of that node and of the nodes under it,
        rendering only the part of drawn that holds it; whether it could: the drawing is as the last render wrote it, and
        drawn differs from what that render drew in the node's name alone (*RenamedAlone*)."""
        last = renders_kept(graph).last(self._drawing, self._format, files)
        parts = formats.drawn_parts(drawn) if last is not None and last.keys is not None and last.parts is not None else None
        rename = RenamedAlone.between(last.parts, parts, was, now) if parts is not None else None
        if rename is None or not self._is_as_written(last):
            return False
        held = self._held
        part, rendered = self._rendered_alone(formats, formats.part_drawn(drawn, now))
        ids, words = rename.ids_of(last.keys, part), DrawnIds(self._format)
        text = words.cells_renamed(held, ids, words.words_on(str(rendered.content), rename.own_cells(part))) if ids is not None else None
        if text is None:
            return False
        self._written(text)
        self._keep(graph, files, RenderKept(rename.keys_after(last.keys, ids), parts, text))
        return True

    def removed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore) -> bool:
        """Draw a removal of a node the drawing drew no cell of its own for (before, *DrawnBefore* ``draws_its_node``),
        such as a control drawn in its region's strip of actions, over the drawing from the model graph now holds of
        files: the cells that drew it drawn again without it, each cell given the id the render before gave the cell
        drawn for the same nodes (``renamed``, the node's path unchanged); whether the graph held a model of files to
        draw. A node with cells of its own is taken off with no render (``taken_out``), as one is that has cells of its
        own on the drawing as it is now (``_as_drawn_now``), though it had none when the removal was made."""
        now = self._as_drawn_now(before, graph)
        if now.draws_its_node:
            self.taken_out(now, graph)
            return True
        return self.renamed(formats, graph, files, now, now.path)

    def taken_out(self, removed: DrawnBefore, graph: Any = None) -> None:
        """Take a removal off the drawing: each cell the render before it drew for the removed node or a node under it
        (removed, *DrawnBefore* ``of_its_node``), each cell drawn inside one and each arrow that joins one, every other
        line as it was. Nothing is rendered after the removal, since the cells it takes off are known by their paths.
        The last render of the drawing graph keeps, when the drawing was as it wrote it, is kept without the removed
        node's parts and cells (*RendersKept* ``taken_out``), so the next edit of one part still draws that part alone.
        With graph, the cells are those the drawing holds now (``_as_drawn_now``)."""
        held, own = self._held, (self._as_drawn_now(removed, graph) if graph is not None else removed).of_its_node()
        text = DrawnIds(self._format).taken_out(held, own.ids)
        self._written(text)
        if graph is not None:
            renders_kept(graph).taken_out(self._drawing, self._format, held, text, own)

    def _as_drawn_now(self, before: DrawnBefore, graph: Any) -> DrawnBefore:
        """before, what the drawing drew when an edit was made, with the ids its cells hold now, each keyed by the nodes
        it draws, when the drawing is as a render drawn over it wrote it (*RendersKept* ``drawn_over``). The drawing
        of an earlier edit, drawn after that edit's answer on a thread of its own (*WritesAfterAnswer*), may have written
        the drawing since, giving a renamed node's cells new ids, so the ids found when the edit was made name cells the
        drawing no longer holds: a class renamed twice kept a card of its middle name beside the card of its last one
        (card 549a3053d6cb). Its keys hold the paths the graph held when it was rendered: brought to the paths held when
        the edit was made (*ChangeLog* ``changes_since``), or, for a render made once the graph took this edit, as the
        drawing drew this edit already (*DrawnBefore* ``drawn_past``), since that render's thread took the Change Log's
        turn only after the next edit (card 10b7e773313b)."""
        over = renders_kept(graph).drawn_over(self._drawing, self._format, self._held_as_it_is)
        if over is None:
            return before
        keys, drawn_at = over.cells.keys, over.changes[1]
        if before.at is None or drawn_at is None:
            return replace(before, drawn=keys)
        if drawn_at > before.at:
            return before.drawn_past(keys, drawn_at)
        return replace(before, drawn=keys.moved(graph.changes.changes_since(drawn_at, until=before.at).path_of))

    def _keys_now(self, over: RenderKept, graph: Any) -> DrawnKeys:
        """The keys of the cells over, a render drawn over the drawing, drew, each path where every change graph's
        Change Log kept since that render left its node, the log read once (*ChangeLog* ``changes_since``)."""
        keys, drawn_at = over.cells.keys, over.changes[1]
        return keys if drawn_at is None else keys.moved(graph.changes.changes_since(drawn_at).path_of)

    def _rendered_alone(self, formats: Any, drawn: object, onto: str = "", graph: Any = None) -> tuple[DrawnKeys, Any]:
        """drawn rendered by itself onto onto, a drawing, onto no drawing when it is empty, and the ids it gives its
        cells, each keyed by the paths of the nodes it draws; with graph, with the graph let go while it renders when it
        may be (``_rendered_apart``)."""
        apart = self._rendered_apart(formats, drawn, graph, onto, self._held) if graph is not None else None
        if apart is not None:
            rendered, keys = apart
        else:
            with DrawnPaths.gathering() as keys:
                rendered = formats.render(RenderRequest(self._format, previous=onto, drawn=drawn))
        return DrawnIds(self._format).keyed(str(rendered.content), keys), rendered

    def _keep(self, graph: Any, files: list[Path], render: RenderKept, drawn_at: tuple[int, int] | None = None) -> None:
        """Keep render as the drawing's last render (*RendersKept*), made on graph as it was when drawn_at counted its
        changes (``_changes_of``), before a render that let go of the graph while the next edit was made; as it is now
        without. A render stamped once it was written was taken as one of the graph that edit changed (card
        5503fe95fede)."""
        renders_kept(graph).keep(self._drawing, self._format, files, replace(render, changes=drawn_at if drawn_at is not None else _changes_of(graph)))

    @property
    def _held(self) -> str:
        return "".join(self._texts.of(self._drawing))

    @property
    def _held_as_it_is(self) -> str:
        """The drawing as the file holds it now, a hand edit the graph has not read yet included: what the cells before
        an edit are found on, which writes nothing."""
        try:
            return self._held
        except FileChangedOutside as changed:
            return "".join(changed.now)

    def _written(self, text: str) -> None:
        """Write text as the drawing, through the text the graph keeps of it, when it differs."""
        if text != self._held:
            self._texts.write(self._drawing, text.splitlines(keepends=True))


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


def _top_part_changed(before: tuple[DrawnPart, ...], after: tuple[DrawnPart, ...]) -> str:
    """The path of the one part at the top of a model whose parts, those at its path or under it, differ between before
    and after, the parts a drawing showed and shows now, every other part at the top the same and in the same order;
    empty when no part differs, or more than one does, or a part is held at no path."""
    was, now = _by_top_part(before), _by_top_part(after)
    if [top for top, _parts in was] != [top for top, _parts in now] or len({top for top, _parts in now}) != len(now):
        return ""
    changed = [top for (top, held), (_top, shown) in zip(was, now) if held != shown]
    return changed[0] if len(changed) == 1 else ""


def _stands_clear(ids: DrawnIds, held: str, part: str, keys: DrawnKeys, before: DrawnKeys, tops: list[str], top: str) -> bool:
    """Whether part, the part at top drawn alone, stands clear across the drawing of every cell the last render drew for
    the parts at the top of the model beside it (keys, the part's own cells before taken out), after those before it in
    tops and before those after it, so the drawing read back by where its cells sit finds each part as it did: a story
    added to an epic that crowds the next epic's cards is drawn with the whole map, which lays out again what it must."""
    own, spans, at = set(before.ids), ids.spans(held), tops.index(top)
    beside: tuple[list[float], list[float]] = ([], [])
    for cell, key in keys.keys.items():
        held_at = key[0].split("/", 1)[0] if len(key) > 1 else ""
        if cell in own or cell not in spans or held_at not in tops or held_at == top:
            continue
        beside[tops.index(held_at) > at].extend(spans[cell])
    drawn = [end for cell, span in ids.spans(part).items() if cell not in PAGE_CELLS for end in span]
    left, right = beside
    return not drawn or ((not left or max(left) <= min(drawn)) and (not right or max(drawn) <= min(right)))


def _by_top_part(parts: tuple[DrawnPart, ...]) -> list[tuple[str, list[DrawnPart]]]:
    """parts, in order, gathered by the part at the top of the model each is at or under."""
    gathered: list[tuple[str, list[DrawnPart]]] = []
    for part in parts:
        top = part.path.split("/", 1)[0]
        if not gathered or gathered[-1][0] != top:
            gathered.append((top, []))
        gathered[-1][1].append(part)
    return gathered


def _at_or_under(path: str, node: str) -> bool:
    """Whether path is node's path or the path of a node under it."""
    return bool(node) and (path == node or path.startswith(node + "/"))


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
