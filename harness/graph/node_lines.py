"""NodeLines. The lines one node of the knowledge graph is written on in its file, which it writes over, takes out,
moves, or puts lines in after, changing only those lines of the file and moving the places of the other nodes of the
file as a read of it would name them."""

from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.graph.file_texts import FileTexts
from harness.graph.rendered_over import RenderedOver
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.markdown.markdown import MarkdownText
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.graph.location import Location

# The fact a markdown file's File node keeps the lines of each of its headings in, read again after each write.
_SECTIONS_FACT = "sections"


class LinesNotHeld(Exception):
    """A node's lines were to be written over or taken out at a span that holds no line of its file, such as the span
    (0, 0) a writer answers when it cannot find the node's row; nothing is written. It names the node, the file and the
    span, so the writer that gave the span is found."""

    def __init__(self, node: Node, file: str, start: int, end: int) -> None:
        super().__init__(f"no line of {file} holds {node.name}: its lines {start} to {end} are not lines of the file, so nothing is written")
        self.node = node
        self.file = file
        self.start = start
        self.end = end


class NodeLines:
    """*NodeLines* are the lines node is written on in its file: the span the node names (``node.written_span``, its
    source's first to last line unless its format says more, such as a markdown heading's description under it), in
    the text *FileTexts* keeps of the file. Each write changes that text and the file, then moves the lines of every
    other node of the practice read from the file by as many lines as it added or took out, so the graph names their
    places as a read of the file would, and keeps the file's heading sections as the file now reads."""

    def __init__(self, node: Node, texts: FileTexts, place: Location | None = None) -> None:
        self._node = node
        self._texts = texts
        # Where node is written in another format than its own file's (``node.places``), when these are those lines.
        self._place = place
        # The first line and the count of the lines its last write put in between two lines of the file, which an add
        # the graph refuses takes out again (``taken_back``); none when its last write put none in.
        self._put: tuple[int, int] | None = None

    @property
    def text(self) -> list[str]:
        """Its lines as the file now holds them, without their line endings."""
        start, end = self._span
        return [line.rstrip("\r\n") for line in self._file_lines[start - 1:end]]

    def renamed(self, old: str, new: str) -> bool:
        """Write new in place of old in its first line, such as a markdown heading, the last place the line writes it
        every link around it kept; whether the line wrote old, and so was written."""
        heading = self.text[0]
        at = heading.rfind(old)
        if at < 0:
            return False
        self._first_written_over(heading[:at] + new + heading[at + len(old):])
        return True

    def _first_written_over(self, line: str) -> None:
        start, _ = self._span
        self._replace(start, start, [line])

    def write_over(self, lines: list[str]) -> None:
        """Write lines in place of its own, every line after them moved by as many as lines adds or takes out."""
        start, end = self._span
        self._replace(start, end, lines)

    def rendered_over(self, before: list[str], after: list[str]) -> bool:
        """Write after, its node as its format's adapter renders it once edited, over its own lines, which the adapter
        rendered as before: only the lines the edit changed in the render are written, each over the line of the file
        that writes it, so every line a person wrote that the edit did not change stays as they wrote it; whether each
        changed line was found in the file, and so was written. A render that moves one stretch of its lines to another
        place among them, such as a scenario moved before another, is written as that move first, so every node written
        in the lines moved keeps its place in them (``_move_block``), then any line the render writes apart from it,
        such as a blank line between two blocks."""
        edits = RenderedOver(before, self.text).edits(after)
        if edits is None:
            return False
        moved, changes = edits
        if moved is not None:
            start, end, target = moved
            first, _ = self._span
            self._move_block(first + start, first + end - 1, first + target, self._file_lines[first + start - 1:first + end - 1])
            if not changes:
                return True
        first, _ = self._span
        ended = self._own_end()
        for start, end, written in changes:
            # Each change is written over its own lines only, so every node of the file below it moves by as many lines.
            self._replace(first + start, first + end - 1, written)
        if ended:
            self._spans_through(ended + sum(len(written) - (end - start) for start, end, written in changes))
        return True

    def _spans_through(self, last: int) -> None:
        """Its node ending no earlier than last, the line its own last line ends on once moved by as many lines as the
        changes written added or took out: a line the render put after the node's last, such as a context added to a
        describe's last block, is the node's too, as it is each node of the file holding it that ended where it did. The
        lines may run past the node's own, such as the blank line a heading's lines end on, and those stay after it."""
        place = self._own_place()
        ended = place[2] if place is not None else None
        if not ended or last <= ended:
            return
        place[2] = last
        source = self._node.source
        if self._is_source():
            source.end_line = last
        holder = self._in_graph.edge_index.direct_parent(self._node)
        while holder is not None and holder.source is not None and holder.source.file == self._file and holder.source.end_line == ended:
            holder.source.end_line = last
            holder = self._in_graph.edge_index.direct_parent(holder)

    def _own_end(self) -> int | None:
        """The last line its node itself is written on, before any line is written."""
        place = self._own_place()
        return place[2] if place is not None else None

    def _is_source(self) -> bool:
        """Whether its lines are those its node was read from, rather than a place it is written in another format."""
        source = self._node.source
        return source is not None and (self._place is None or (source.file == self._file and self._begins_in_its_lines(source.start_line)))

    def _begins_in_its_lines(self, line: int) -> bool:
        """Whether its node, which the graph holds from line, begins within its lines: at the first of them, or below
        the decorators a class of code is written under, which are lines of the class too."""
        return self._place.line <= line <= max(self._place.end_line or 0, self._place.line)

    def _own_place(self) -> list | None:
        """Where its node itself is written, [file, first line, last line]: its source, or the place it is written in
        another format beginning within its lines."""
        if self._is_source():
            source = self._node.source
            return [source.file, source.start_line, source.end_line]
        if self._place is None:
            return None
        return next((place for place in (self._node.data.get(WRITTEN_IN_FACT) or {}).values() if place and place[0] == self._file and self._begins_in_its_lines(place[1])), None)

    def taken_back(self) -> None:
        """Take out the lines its last write put in, such as a new node's card the graph's read of the file refused,
        every line after them moved up again, so the file and the places of the nodes read from it are as they were
        before; nothing when its last write put no line in."""
        if self._put is None:
            return
        start, count = self._put
        self._replace(start, start + count - 1, [])

    def take_out(self) -> None:
        """Take its lines out of the file, every line after them moved up."""
        start, end = self._span
        self._replace(start, end, [])

    def taken_out_apart(self) -> None:
        """Take its lines out of the file with the blank lines that part them from the lines above, when blank lines
        or the file's end follow them, as a declaration among others is parted from them: the lines around it stay
        parted as they were, and the file ends as it did."""
        start, end = self._span
        lines = self._stripped
        if end == len(lines) or not lines[end].strip():
            while start > 1 and not lines[start - 2].strip():
                start -= 1
        self._replace(start, end, [])

    def put_after(self, above: NodeLines | None, lines: list[str]) -> None:
        """Put lines in just after above's lines, or at the top of the file when none, and place the node on the first
        of them; every line after them moved down."""
        at = above._span[1] + 1 if above is not None else 1
        self._replace(at, at - 1, lines)
        self._node.source.file, self._node.source.start_line, self._node.source.end_line = self._file, at, at
        self._node.files_changed()

    def rewrite_file(self, text: str) -> None:
        """Write its file as text, as a format writes a change it makes in it, such as a thin slice's bullet taken out
        of one increment and put in another: each run of lines the texts differ in is written over alone (``_runs_changed``),
        the lowest first, so every node moves by as many lines as the runs above it added or took out, one between two
        runs too."""
        held, lines = self._file_lines, text.splitlines(keepends=True)
        moves, count = [], len(held)
        for start, end, added in reversed(_runs_changed(held, lines)):
            count += added - (end - start)
            moves.append((_replaced(start + 1, end, added), count))
        self._write_moving(lines, moves)

    def move_before(self, other: NodeLines) -> None:
        """Move its block of lines to just before other's, every node of the file between them moved with the block."""
        start, end = self._span
        target = other._span[0]
        if start <= target <= end + 1:
            return
        self._move_block(start, end, target, self._file_lines[start - 1:end])

    def _move_block(self, start: int, end: int, target: int, block: list[str]) -> None:
        """Lines start to end taken out and block, those lines as the move writes them, put just before line target,
        every node between moved with them; where they are when target is their first line."""
        lines = self._file_lines
        self._refuse_unheld(start, end, len(lines))
        self._refuse_unheld(target, target - 1, len(lines))
        rest = lines[:start - 1] + lines[end:]
        place = target - 1 if target <= start else target - 1 - len(block)
        self._write(rest[:place] + block + rest[place:], _block_moved(start, end, target))

    @property
    def place(self) -> Location | None:
        """Where the lines are in a file other than the one the node was read from; none for the lines it is read from."""
        return self._place

    @property
    def _file(self) -> str:
        return self._place.file if self._place is not None else self._node.source.file

    @property
    def _path(self) -> Path:
        return Path(self._in_graph.source_root) / self._file

    @property
    def _in_graph(self) -> PracticeNodes:
        return self._node.practice.reading.in_graph

    @property
    def _file_lines(self) -> list[str]:
        return self._texts.of(self._path)

    @property
    def _span(self) -> tuple[int, int]:
        if self._place is not None:
            return self._place.line or 0, self._place.end_line or 0
        return self._node.written_span(self._stripped)

    @property
    def _stripped(self) -> list[str]:
        """The file's lines without their line endings."""
        return [line.rstrip("\r\n") for line in self._file_lines]

    def _replace(self, start: int, end: int, lines: list[str]) -> None:
        """Lines start to end replaced by lines, each given the file's line ending; refused (*LinesNotHeld*) when start to
        end are not lines of the file, or the place just after its last line to put lines in, since slicing the file at
        line 0 or past its end writes the file again inside itself."""
        ending = self._texts.new_line(self._path)
        held = self._file_lines
        self._refuse_unheld(start, end, len(held))
        self._write(held[:start - 1] + [f"{line}{ending}" for line in lines] + held[end:], _replaced(start, end, len(lines)))
        self._put = (start, len(lines)) if end == start - 1 and lines else None

    def _refuse_unheld(self, start: int, end: int, last: int) -> None:
        """Refuse (*LinesNotHeld*) start to end unless they are lines 1 to last of the file, or no line at all just
        before line start, where lines are put in, as far down as just after the last."""
        if start < 1 or end < start - 1 or end > last:
            raise LinesNotHeld(self._node, self._file, start, end)

    def _write(self, lines: list[str], line_after: Callable[[int], int]) -> None:
        """Write lines as the file, then move the graph's nodes read from it as line_after moves a line."""
        self._write_moving(lines, [(line_after, len(lines))])

    def _write_moving(self, lines: list[str], moves: list[tuple[Callable[[int], int], int]]) -> None:
        """Write lines as the file, then move the graph's nodes read from it by each of moves in turn: how it moves a
        line, with the file's count of lines once it has. The moves are what a read of the file just written gives, so
        they count as made by the file (``GraphBuild.changed_by``): the worker's last answer then stands for the graph
        once it reads the file again, rather than the next refresh sending the worker the whole graph (#197)."""
        self._texts.write(self._path, lines)
        graph = self._node.practice.reading.graph
        since = None if graph is None else graph.build.revision
        for line_after, last in moves:
            self._moved(line_after, last)
        self._file_read_again()
        if graph is not None:
            graph.build.changed_by([whole_path(self._path)], since)

    def _moved(self, line_after: Callable[[int], int], last: int) -> None:
        """Every node the graph read from this file, in every practice it holds, since a code file one practice reads
        as classes another reads as building blocks: its source and each other place it is written in this file moved
        as line_after moves a line, and each line a fact of its practice's own keeps (``PracticeReading.lines_moved``),
        no node ending past last, the file's last line then. The practice's node of the file itself is read again apart
        (``_file_read_again``)."""
        if getattr(line_after, "moves_no_line", False):
            # Lines written over by as many lines, as a rename writes a heading, move no node: walking every node of
            # every practice to move none took 40 to 50 ms of a story's rename on this repository, twice.
            return
        file = self._file
        for practice_nodes in self._practices_reading():
            held = practice_nodes.file_node(file)
            reading = practice_nodes.practice.reading
            for node in practice_nodes.naming_lines_of(file):
                if node is not held:
                    self._move_source(node, line_after, last)
                written = node.data.get(WRITTEN_IN_FACT)
                if written and any(place and place[0] == file for place in written.values()):
                    node.data[WRITTEN_IN_FACT] = {name: self._place_moved(place, line_after) for name, place in written.items()}
                reading.lines_moved(node, file, line_after)

    def _file_read_again(self) -> None:
        """Each practice's node of the file given the file's lines as they are now: its last line, and its heading
        sections when it keeps them."""
        for practice_nodes in self._practices_reading():
            held = practice_nodes.file_node(self._file)
            if held is None or held.source is None:
                continue
            if held.has_fact(_SECTIONS_FACT):
                held.data[_SECTIONS_FACT] = [list(section) for section in MarkdownText("".join(self._file_lines)).sections()]
            held.source.end_line = max(1, len(self._file_lines))

    def _practices_reading(self) -> list[PracticeNodes]:
        """The nodes of this node's practice, then of each other practice its graph holds on the same source root, so
        a path from that root names this file in each of them: the same folder, however each root spells it."""
        graph = self._node.practice.reading.graph
        others = [] if graph is None else [practice.reading.in_graph for practice in graph.practices.opened.values() if practice is not self._node.practice]
        root = whole_path(self._in_graph.source_root)
        return [self._in_graph, *(nodes for nodes in others if nodes is not None and whole_path(nodes.source_root) == root)]

    def _move_source(self, node: Node, line_after: Callable[[int], int], last: int) -> None:
        """node's source moved as line_after moves a line, when it is read from this file, ending no further than last,
        the file's last line."""
        source = node.source
        if source is None or source.file != self._file or not source.start_line:
            return
        if _ends_in_taken_out(source.start_line, source.end_line, line_after):
            source.start_line, source.end_line = line_after(source.start_line), _end_above_taken_out(source.start_line, source.end_line, line_after)
            return
        source.start_line, source.end_line = line_after(source.start_line), line_after(source.end_line) if source.end_line else source.end_line
        # No node ends past the file, as one that held lines taken out of its end did.
        source.end_line = min(max(source.end_line, source.start_line), last) if source.end_line else source.end_line

    def _place_moved(self, place: list, line_after: Callable[[int], int]) -> list:
        if not place or place[0] != self._file or len(place) < 3 or not place[1]:
            return place
        if _ends_in_taken_out(place[1], place[2], line_after):
            return [place[0], line_after(place[1]), _end_above_taken_out(place[1], place[2], line_after), *place[3:]]
        return [place[0], line_after(place[1]), line_after(place[2]) if place[2] else place[2], *place[3:]]


def _ends_in_taken_out(start: int, end: int, line_after: Callable[[int], int]) -> bool:
    """Whether a node written on lines start to end holds lines line_after took out at its end: it ends among them and
    begins above them, such as the card a member at its foot was taken out of, or the context a last aggregate moved up
    was under."""
    span = getattr(line_after, "span", None)
    return span is not None and bool(end) and not span[0] <= start <= span[1] and span[0] <= end <= span[1]


def _end_above_taken_out(start: int, end: int, line_after: Callable[[int], int]) -> int:
    """The last line of a node written on lines start to end once line_after took lines out at its end: as far above
    the line that followed them as it was, never above its first line."""
    span = line_after.span
    return max(line_after(start), line_after(span[1] + 1) - 1 - (span[1] - end))


def _runs_changed(held: list[str], lines: list[str]) -> list[tuple[int, int, int]]:
    """Each run of held's lines that lines writes otherwise, in order: the count of held's lines above it, that of those
    down to its end, and how many lines are written there. Only the lines between those both start and end with are
    compared, since comparing a whole story map for one bullet takes longer than the edit."""
    same = min(len(held), len(lines))
    top = next((at for at in range(same) if held[at] != lines[at]), same)
    foot = next((back for back in range(same - top) if held[-1 - back] != lines[-1 - back]), same - top)
    compared = SequenceMatcher(None, held[top:len(held) - foot], lines[top:len(lines) - foot])
    return [(top + start, top + end, until - at) for tag, start, end, at, until in compared.get_opcodes() if tag != "equal"]


def _replaced(start: int, end: int, added: int) -> Callable[[int], int]:
    """Where a line goes once lines start to end are replaced by added lines: a line above stays, a line below moves by
    the difference, and a line inside stays inside the new lines, on their last when it was past them."""
    removed = end - start + 1

    def line_after(line: int) -> int:
        if line < start:
            return line
        if line > end:
            return line + added - removed
        return min(line, start + max(added, 1) - 1)

    if not added:
        # The lines taken out, which a node holding them at its end keeps its end by (``NodeLines._move_source``).
        line_after.span = (start, end)
    # As many lines written over as were there move no line (``NodeLines._moved``).
    line_after.moves_no_line = added == removed
    return line_after


def _block_moved(start: int, end: int, target: int) -> Callable[[int], int]:
    """Where a line goes once lines start to end are moved to just before line target."""
    size = end - start + 1

    def line_after(line: int) -> int:
        if start <= line <= end:
            return line - start + (target if target <= start else target - size)
        if target < start and target <= line < start:
            return line + size
        if target > end and end < line < target:
            return line - size
        return line

    # The lines moved, which a node holding them at its end keeps its end by (``NodeLines._move_source``).
    line_after.span = (start, end)
    return line_after
