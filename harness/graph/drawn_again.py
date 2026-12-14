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

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.drawn_ids import DrawnIds, DrawnKeys, DrawnPaths
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import DrawnPart, RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.render_stamps import RenderedBy, RenderStamps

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
    of it but its size, time and a hash of what was written (CDR 0006): a drawing changed by hand since the graph wrote
    it is refused (*FileChangedOutside*) rather than drawn over."""

    def __init__(self, stamps: RenderStamps, drawing: Path, format: Format, by: RenderedBy | None = None) -> None:
        self._stamps = stamps
        self._drawing = drawing
        self._format = format
        # The practice and fidelity whose render the drawing is, kept on its stamp; none keeps whose its stamp says.
        self._by = by

    def drawn(self, formats: Any, drawn: object, graph: Any) -> None:
        """Draw drawn, a model graph holds, over the drawing through formats, the practice's, keeping what only the
        drawing held."""
        held = self._held
        apart = self._rendered_apart(formats, drawn, graph, held, held)
        rendered = apart[0] if apart is not None else formats.render(RenderRequest(self._format, previous=held, drawn=drawn))
        self._kept_onto(held, rendered, held)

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

    def _kept_onto(self, before: str, rendered: Any, held: str) -> None:
        """Write rendered, a render of the model, onto before, the drawing as it is to be drawn over, keeping each cell
        a person placed where they placed it and what only the drawing held (*KeptDocument*); held is the drawing as it
        was read for this draw."""
        self._written(self._merged(before, rendered), held)

    def _merged(self, before: str, rendered: Any) -> str:
        """rendered, a render of the model, as it is written onto before."""
        kept = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        if Path(self._drawing).suffix == Whiteboard.SUFFIX:
            kept = Whiteboard.published_to(Whiteboard.titled_for(kept, self._drawing), Whiteboard.board_in(before, self._drawing))
        return kept

    def drawn_from_graph(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Draw the model graph holds of files, the file the drawing is beside, over the drawing; whether the graph held
        a model of them to draw."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        self.drawn(formats, drawn, graph)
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
        model of them. A practice that says the parts its drawings show, or whose render onto a drawing keeps what only
        the drawing holds, as UX's (``_over_drawing``), renders the model alone, onto no drawing; one that says none and
        draws over the drawing, as Clean Engineering's class diagrams, renders it onto the drawing as it is
        (``_held_as_it_is``), which keeps each card where it is and each arrow's route: drawn onto no drawing, a class
        diagram laid out every card and routed every arrow again, 35 to 44 s before a class was taken off
        tools-model.md, where onto the drawing it took 0.05 s (card 6c328cb97f39). The render is made only to say the
        ids (*DrawnPaths* ``saying_ids_only``), so an arrow the drawing does not hold yet is not routed before the edit
        is answered: on a class diagram 44 arrows behind its model that took 65 s (card 31d9b81ec20e)."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return DrawnKeys()
        onto = self._held_as_it_is if _over_drawing(formats, formats.drawn_parts(drawn)) else ""
        with DrawnPaths.saying_ids_only():
            return self._rendered_alone(formats, drawn, onto=onto)[0]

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
        on_disk, ids, drawn_before = self._held, DrawnIds(self._format), before.drawn_now(graph.changes, now)
        over = _over_drawing(formats, formats.drawn_parts(drawn))
        with DrawnPaths.held(drawn_before), _saying_ids_only(over):
            after, rendered = self._rendered_alone(formats, drawn, onto=on_disk if over else "")
        held = ids.taken_out(on_disk, [*ids.unpaired(drawn_before, after), *before.gone_now(graph.changes)])
        held = ids.rekeyed(held, ids.paired(drawn_before, after))
        if over:
            after, rendered = self._rendered_alone(formats, drawn, onto=held, graph=graph)
        self._kept_onto(held, rendered, on_disk)
        return True

    def removed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore) -> bool:
        """Draw a removal of a node the drawing drew no cell of its own for (before, *DrawnBefore* ``draws_its_node``),
        such as a control drawn in its region's strip of actions, over the drawing from the model graph now holds of
        files: the cells that drew it drawn again without it, each cell given the id the render before gave the cell
        drawn for the same nodes (``renamed``, the node's path unchanged); whether the graph held a model of files to
        draw. A node with cells of its own is taken off with no render (``taken_out``)."""
        if before.draws_its_node:
            self.taken_out(before)
            return True
        return self.renamed(formats, graph, files, before, before.path)

    def taken_out(self, removed: DrawnBefore) -> None:
        """Take a removal off the drawing: each cell the render before it drew for the removed node or a node under it
        (removed, *DrawnBefore* ``of_its_node``), each cell drawn inside one and each arrow that joins one, every other
        line as it was. Nothing is rendered after the removal, since the cells it takes off are known by their paths."""
        held = self._held
        self._written(DrawnIds(self._format).taken_out(held, removed.of_its_node().ids), held)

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

    @property
    def _held(self) -> str:
        """The drawing as it is on disk, read for this draw alone; refused when a person changed it since the graph
        wrote it (*FileChangedOutside*)."""
        return self._stamps.read(self._drawing)

    @property
    def _held_as_it_is(self) -> str:
        """The drawing as the file holds it now, a hand edit included: what the cells before an edit are found on,
        which writes nothing."""
        return self._stamps.as_it_is(self._drawing)

    def _written(self, text: str, held: str) -> None:
        """Write text as the drawing when it differs from held, the drawing as it was read for this draw, keeping only
        its stamp; stamp the drawing as it is otherwise, so a hand edit made after this draw is refused too."""
        if text != held:
            self._stamps.write(self._drawing, text, self._by)
        elif text:
            self._stamps.stamp(self._drawing, text, self._by)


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
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
