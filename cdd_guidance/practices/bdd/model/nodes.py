"""BDD node types: the describe tree a spec is read into, each node bound to the graph."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Optional

from harness.agent_tools import agent_tool, agent_toolset
from harness.graph.file_texts import FileTexts
from harness.graph.location import Location
from harness.graph.model_node import ModelChildren
from harness.annotations.name import Name
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_lines import NodeLines
from harness.graph.node_names import NodeNames
from harness.graph.change_log import NodeChange
from harness.graph.edit_write import EditWrite
from harness.graph.node_add import NodeAdd
from harness.graph.node_links import LINK_EDITS
from harness.graph.node_move import NodeMove
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode, persisted
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import mcp
from harness.graph.graph import Graph, Node

from cdd_guidance.practices.bdd.model.block_links import ALIGNS_WITH, SPECIFIES, link_line_written
from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.source_code import CodeBody, CodeReadWith


_EXPECT_PRIVATE = re.compile(r"(?:expect\s*\([^)]*\._\w+|expect\([^)]*\)\.to\([^)]*\._\w+)")
_DIRECT_PRIVATE = re.compile(r"(?:result|output|instance|obj|subject|sut|actual|entity|self\.\w+)\s*\.\s*_\w+")
_PRIVATE_METHOD_CALL = re.compile(r"(?:result|output|instance|obj|subject|sut|entity)\s*\.\s*_\w+\s*\(")
_EXPECT = re.compile(r"\bexpect\s*\(")
_IMPLEMENTATION = re.compile(r"\b(mock|import|require)\b")
# Shared setup a describe or context runs before its observations: `with before.each:`, `beforeEach(`.
_SETUP_HOOK = re.compile(r"\bbefore(?:\.each|\.all|Each|All)\b")


def private_probe_in_text(text: str, start_line: int) -> dict:
    """First line that asserts on, reads, or calls a private member; empty when there is none."""
    for line_number, line in enumerate(text.splitlines(), start=start_line):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//")):
            continue
        if _EXPECT_PRIVATE.search(stripped):
            return {"line": line_number, "kind": "assertion reaches a private member"}
        if _DIRECT_PRIVATE.search(stripped):
            return {"line": line_number, "kind": "probe reads private state"}
        if _PRIVATE_METHOD_CALL.search(stripped):
            return {"line": line_number, "kind": "call reaches a private method"}
    return {}


# The types of node that hold blocks: a spec, a describe and a context.
_SPEC_KINDS = ("Spec", "Description", "Context")


def spec_written_in(format: str, block: Node) -> bool:
    """Whether a file of format writes the spec block is in, or any block of that spec, as the graph places them: then
    format should write every block of it, such as the markdown of a spec a realization draws; a spec none draws has
    nothing there (issue #233)."""
    edges = block.practice.reading.in_graph.edge_index
    while (parent := edges.direct_parent(block)) is not None and parent.type in _SPEC_KINDS:
        block = parent
    under = [block]
    while under:
        each = under.pop()
        if format in each.places:
            return True
        under.extend(edges.direct_children(each))
    return False


class BehaviorNode(CodeReadWith):
    """A describe-tree node read from spec code (*CodeReadWith*). Knows its own source lines and loads the facts BDD
    rules read. Its code holds its own lines, as a markdown file holds its headings, so each edit is written there as
    the edit is made (``writes_edit_in``): rendered through its format's adapter over its own span, the one block a
    render of the whole spec would write (``PersistentNode.rendered``), and taken by the graph from there."""

    graph_facts = ("expect_count", "has_implementation", "private_probe")

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a block: its own spec's code holds its lines, so takes every edit on them as it
        is made; every other format renders a rename through its adapter over the block's span there; any other edit
        as every node's."""
        if format == self.lines_format:
            return EditWrite.OWN_LINES
        return self._renders_in(format, edit) if edit == "rename" else super().writes_edit_in(format, edit)

    def moved_under(self, parent: PersistentNode, before: str = "") -> BehaviorNode:
        """Move this block, with every block under it, under parent (``PersistentNode.moved_under``), and give every
        block of its spec the lines the spec, rendered with it there, now writes it at."""
        super().moved_under(parent, before)
        self._spec.lines_read_again()
        node = self._graph_node
        node.practice.reading.block_taken(node.source.file, node.path)
        return self

    def lines_moved_under(self, move: NodeMove) -> bool:
        """Render the spec holding it with this block where move puts it, its lines indented as that place's are: the
        one block that holds both the place it leaves and the one it takes (*HoldsBlocks* ``span_edited``)."""
        spec = self._spec
        arguments = {"path": self.graph_path, "parent": move.parent.path, "before": move.sibling.path if move.sibling is not None else ""}
        return spec._span_rendered(self.lines_format, spec._own_place, _MOVE_UNDER, arguments)

    @property
    def _spec(self) -> HoldsBlocks:
        """The spec this block is in, as a node its edits render."""
        edges, node = self._graph_node.practice.reading.in_graph.edge_index, self._graph_node
        while node.type != "Spec":
            node = edges.direct_parent(node)
            if node is None:
                raise OwnLinesNotWritten(self, "hold")
        return _holding(node, node.practice, self.change_file)

    def __init__(self, name: str, sequential_order: int = 1, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.line = 0
        self.end_line = 0
        # The block its language opened it as, such as `describe` or `it`, which a rename opens it as again.
        self.opened_as = ""
        # The format's model that read it standing alone, which renders it again; none for a block read in a whole spec.
        self.read_in: Any = None
        # The edit the block holding it made for this block's last move, removal or addition, by the tool's operation and
        # the block's path, which each other format writes as the block's own format wrote it (``lines_written_in``).

    def _nothing_to_write_in(self, format: str) -> bool:
        """Whether a block with no place in format has nothing to write there: as every node, and when format writes
        no block of its spec (``spec_written_in``)."""
        return super()._nothing_to_write_in(format) or not spec_written_in(format, self._graph_node)

    def load_span_facts(self, span: str) -> None:
        """Fill the facts this node's own lines carry, and what its setup reaches: its lines after its own opening
        line, up to its first child. A line a child holds is the child's fact, so each hit is found on one node."""
        own, first_line = self.own_lines(span)
        own = "\n".join("" if link_line_written(line) else line for line in own.splitlines())
        self.expect_count = len(_EXPECT.findall(own))
        self.has_implementation = bool(_EXPECT.search(own) or _IMPLEMENTATION.search(own) or _SETUP_HOOK.search(own))
        self.private_probe = private_probe_in_text(own, first_line)

    def own_lines(self, span: str) -> tuple[str, int]:
        """The lines this block holds itself, with the number of the first: a describe's or context's setup."""
        return self._setup(span), (self.line or 1) + 1

    def _setup(self, span: str) -> str:
        first_child = min((child.line for child in self.children_blocks()), default=self.end_line + 1)
        return "\n".join(span.splitlines()[1 : first_child - self.line])

    def children_blocks(self) -> list:
        """The contexts and observations nested straight under this block."""
        return [*getattr(self, "contexts", []), *getattr(self, "observations", [])]

    def renamed_block(self, name: str) -> BehaviorNode:
        """Call this block name: its own lines rendered again by its format's adapter under the new name, its heading
        opened as before and every other line as it was, and the knowledge graph calls it name; answer it
        (``PersistentNode.rendered``)."""
        return self.rendered("rename", name=name)

    def moved_block_before(self, other: BehaviorNode) -> BehaviorNode:
        """Move this block to just before other, a block under the same parent: the block holding both rendered again by
        its format's adapter with the two in their new order (*HoldsBlocks* ``block_moved``)."""
        if self._holder_node is not other._graph_node.practice.reading.in_graph.edge_index.direct_parent(other._graph_node):
            raise OwnLinesNotWritten(self, "move_before")
        self._holder.block_moved(self, other)
        return self

    def removed_block(self) -> BehaviorNode:
        """Take this block and every block under it out: the block holding it rendered again by its format's adapter
        without it (*HoldsBlocks* ``block_taken_out``)."""
        self._holder.block_taken_out(self)
        return self

    def lines_written_in(self, format: str, change: NodeChange) -> bool:
        """Write change in format, a format other than its own file's: a move, a removal or an addition is made there by
        the block holding the block it names, found on the graph by the change's path, rendered through format's adapter
        over its place there (*HoldsBlocks* ``written_in``), so a change read back from the log is written as the edit
        was; any other edit as every node writes it (``PersistentNode.lines_written_in``)."""
        if change.operation not in _HOLDER_EDITS:
            return super().lines_written_in(format, change)
        return self._written_by_holder(self._graph_node.practice, format, change)

    @classmethod
    def removal_replayed_in(cls, graph: Any, change: NodeChange, format: str, call: Any) -> bool:
        """Write change, the removal of a block the graph no longer holds, in format, as graph replays its log: by the
        block that held it, found on the graph by the change's path, as a removal written right after the edit is
        (``_written_by_holder``)."""
        return cls._written_by_holder(graph.practices.named(change.practice), format, change)

    @classmethod
    def _written_by_holder(cls, practice: Any, format: str, change: NodeChange) -> bool:
        """Write change, a move, a removal or an addition, in format by the block holding the block it names, found on
        practice's graph by the change's path and rendered through format's adapter over its place there (*HoldsBlocks*
        ``written_in``); whether it was written, never when no block holds that path."""
        held = [each for each in practice.reading.in_graph.nodes_at_path(_holder_path(change)) if each.source is not None]
        # Two specs of one name in two folders are at one path, so the one written in the change's file is taken.
        holder = next((each for each in held if any(place.file == change.file for place in each.places.values())), next(iter(held), None))
        if holder is None:
            return False
        return holder_edit_written(_holding(holder, practice, change.file), format, change)

    @property
    def _holder_node(self) -> Node | None:
        node = self._graph_node
        return node.practice.reading.in_graph.edge_index.direct_parent(node)

    @property
    def _holder(self) -> HoldsBlocks:
        """The spec, describe or context this block is held in, as a node its edits render: the graph's own object,
        else one of its kind standing on the plain node a graph built in a worker or loaded from its saved JSON holds."""
        parent = self._holder_node
        if parent is None:
            raise OwnLinesNotWritten(self, "hold")
        return _holding(parent, self._graph_node.practice, self.change_file)

    def span_lines(self, texts: FileTexts, place: Location | None) -> NodeLines:
        """Its block in its format's file, at place, else the lines it is read from."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: Any, numbered_from: int = 1) -> BehaviorNode | None:
        """The block lines write, read standing alone by a model of adapter, its format's (``block_read``), lines' first
        numbered numbered_from."""
        return adapter().block_read(lines, numbered_from)

    def span_render(self, read: BehaviorNode) -> list[str]:
        """read rendered by the model that read it, as a render of its whole spec writes it (``block_rendered``)."""
        return read.read_in.block_rendered(read)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this block as its format's adapter read it: a rename calls it its new name. A
        block written on one line has no line under its opening line to write a link on, and refuses one."""
        if operation in LINK_EDITS and read.written is not None and read.written.inline:
            raise OwnLinesNotWritten(self, operation)
        if operation != "rename":
            super().span_edited(read, operation, arguments)
            return
        read.name = arguments["name"]

    def span_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take operation's edit: a rename calls the block by its new name, under the id that
        name gives it, as a read of its lines does."""
        if operation != "rename":
            super().span_taken(moved, operation, arguments)
            return
        node = self._graph_node
        NodeNames(node.practice.reading.in_graph).call(node, arguments["name"])
        if node is not self:
            self.name = arguments["name"]


class HoldsBlocks:
    """*HoldsBlocks* is a spec, describe or context: the block a block added to it, taken out of it or moved in it is
    held in, and so the one node whose lines that edit changes. The edit renders it through its format's adapter before
    and after the edit is made on it as the adapter read it (``PersistentNode.rendered``), only the lines the render
    changed are written, and the knowledge graph takes the edit, each block under it at the lines the adapter now reads
    it at."""

    # The blank lines its file was read with above each block it holds, by the block's place among them, which a render
    # of its format lays each block it then holds out with (*CodeBddModel*); none until a code file is read. A read
    # gives each holder a list of its own, so this empty one is never changed.
    read_gaps: tuple[list[str], ...] | list[list[str]] = ()

    def held_blocks(self) -> list:
        """The blocks held straight in it, in the order its file writes them."""
        raise NotImplementedError

    def first_held(self, kind: str) -> Node | None:
        """The first block it holds on the knowledge graph by an edge of kind, such as a spec's first describe by
        ``descriptions``, in the order the graph holds them; none when it holds none."""
        node = self._graph_node
        held = node.practice.reading.in_graph.edge_index.from_parent(kind, node)
        return held[0].child if held else None

    def hold_blocks(self, blocks: list) -> None:
        """Hold blocks straight in it, in that order, which a render writes them in."""
        raise NotImplementedError

    def block_taken_out(self, block: BehaviorNode) -> None:
        """Render this holder without block, and have the graph drop block and every block under it."""
        self.rendered("take_out", path=block.graph_path)

    def block_moved(self, block: BehaviorNode, before: BehaviorNode) -> None:
        """Render this holder with block just before before, and have the graph hold them so."""
        self.rendered("move", path=block.graph_path, before_path=before.graph_path)

    def child_written(self, add: NodeAdd) -> Node:
        """Render this holder with the new block add puts in it, before the block it names or after every block it holds
        (``span_edited``), and answer the graph's new node, read from its lines."""
        self.rendered(f"new_{add.kind.lower()}", name=add.name, before=add.sibling.path if add.sibling is not None else "")
        edges = self._graph_node.practice.reading.in_graph.edge_index
        return next(each for each in edges.direct_children(self._graph_node) if each.path == add.path)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this holder as its format's adapter read it: a block taken out, moved before
        another, a new block added before one it holds or after them all, or, in a spec, a block moved under another."""
        if operation == _MOVE_UNDER:
            self._block_put_under(read, arguments)
            return
        blocks = read.held_blocks()
        named = [block for block in blocks if _at_path(block, arguments.get("path", ""))]
        if operation in ("take_out", "move") and not named:
            raise OwnLinesNotWritten(self, operation)
        rest = [block for block in blocks if block not in named]
        if operation == "take_out":
            _gaps_kept(read, blocks.index(named[0]), added=False)
            read.hold_blocks(rest)
        elif operation == "move":
            at = next((index for index, block in enumerate(rest) if _at_path(block, arguments["before_path"])), None)
            if at is None:
                raise OwnLinesNotWritten(self, operation)
            read.hold_blocks([*rest[:at], *named, *rest[at:]])
        elif operation in _ADDED_KINDS:
            added = read.add_child(_ADDED_KINDS[operation], arguments["name"])
            at = self._put_before(read, blocks, added, arguments.get("before", ""), operation)
            _gaps_kept(read, at, added=True)
        else:
            super().span_edited(read, operation, arguments)

    def _put_before(self, read: Any, held: list, block: Any, before: str, operation: str) -> int:
        """Have read hold block beside the blocks held: just before the one at the path before, or after them all when
        before is empty; answer its place among them. Refused when read holds none there."""
        at = next((index for index, each in enumerate(held) if _at_path(each, before)), None) if before else len(held)
        if at is None:
            raise OwnLinesNotWritten(self, operation)
        read.hold_blocks([*held[:at], block, *held[at:]])
        return at

    def _block_put_under(self, read: Any, arguments: dict[str, Any]) -> None:
        """Take the block at path out of the block of read, a whole spec, that holds it, and have the one at parent
        hold it, before the one at before or last, its lines indented for that place by the adapter that read it
        (``block_indented``)."""
        path, parent = arguments["path"], arguments["parent"]
        left, holder = _block_read_at(read, path.rsplit("/", 1)[0]), _block_read_at(read, parent)
        block = next((each for each in left.held_blocks() if _at_path(each, path)), None) if left is not None else None
        if block is None or holder is None:
            raise OwnLinesNotWritten(self, _MOVE_UNDER)
        left.hold_blocks([each for each in left.held_blocks() if each is not block])
        self._put_before(holder, holder.held_blocks(), block, arguments["before"], _MOVE_UNDER)
        read.read_in.block_indented(block, parent.count("/"))

    def span_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take operation's edit as a read of the lines just written gives it: the block taken
        out dropped, the block moved held before the other, and this holder and every block under it at the lines the
        adapter now reads it at (``lines_read_again``), the block added then taken from the line that read writes it at
        (``_added_taken``). Each is taken in the file the block is read from, which for a block only a realization
        draws, in a holder read from code, is the realization; a block added is read from the file the edit was written
        in."""
        taken = {
            "take_out": lambda: self._moved_over(arguments["path"], moved).removed(arguments["path"]),
            "move": lambda: self._move_taken(arguments["path"], arguments["before_path"], moved),
        }
        if operation in _ADDED_KINDS:
            if Format.from_extension(Path(self.change_file).suffix).is_code:
                (self if self._graph_node.type == "Spec" else self._spec)._blocks_imported_in(self.change_file)
            self._added_taken(self.lines_read_again(), operation, arguments["name"])
            self._graph_node.practice.reading.block_taken(self.change_file, f"{self._graph_node.path}/{Name(arguments['name']).kebab}")
            return
        if operation not in taken:
            super().span_taken(moved, operation, arguments)
            return
        if not taken[operation]():
            raise OwnLinesNotWritten(self, operation)
        self.lines_read_again()

    def _added_taken(self, read: Any, operation: str, name: str) -> None:
        """Have the knowledge graph take the block called name operation added, read is this holder as its lines now
        read: the part the file the edit was written in begins at the line that writes it (*MovedInGraph*
        ``added_at``), under this holder."""
        added = next((block for block in read.held_blocks() if block.name == name), None) if read is not None else None
        in_graph = self._graph_node.practice.reading.in_graph
        if added is None or MovedInGraph(in_graph, self.change_file).added_at(added.line, self._graph_node) is None:
            raise OwnLinesNotWritten(self, operation)

    def _move_taken(self, path: str, before_path: str, moved: MovedInGraph) -> bool:
        """Have the knowledge graph take the move of the block at path to before the block at before_path; whether it
        could. Two blocks read from different files, one from code and one only a realization draws, keep their order
        in the graph, which holds a joined spec's blocks in its code's order (*GraphReading* ``_join_tree``): the move
        changes only their lines in the realization, which ``lines_read_again`` gives them."""
        block, other = self._read_at(path), self._read_at(before_path)
        if block is not None and other is not None and block.source.file != other.source.file:
            return True
        return self._moved_over(path, moved).made(path, before_path)

    def _moved_over(self, path: str, moved: MovedInGraph) -> MovedInGraph:
        """What moves the block at path in the knowledge graph: moved, over this holder's own file, when the block is
        read from it, else one over the file the block is read from."""
        block = self._read_at(path)
        if block is None or block.source.file == self._graph_node.source.file:
            return moved
        return MovedInGraph(self._graph_node.practice.reading.in_graph, block.source.file)

    def _read_at(self, path: str) -> Node | None:
        """The block of the knowledge graph at path that is read from a file; none when no file holds it."""
        return next((each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if each.source is not None), None)

    def written_in(self, format: str, operation: str, arguments: dict[str, Any]) -> bool:
        """Make operation's edit, which this holder made in its own file for a block it holds, in format: this holder
        rendered through format's adapter over its place there (``PersistentNode._span_rendered``), and it and every
        block under it given the lines the adapter now reads them at there (``lines_read_again``); whether it was
        written. A holder with no place in format has nothing to write there when format is code, which writes a
        realization's spec only once development writes it, nor when format writes no block of its spec, such as the
        markdown of a spec no realization draws (``_nothing_to_write_in``)."""
        own, own_code = format == self.lines_format, Format(format).is_code
        place = self._own_place if own else self._other_place_in(format)
        if place is None and not own:
            return Format(format).is_code or self._nothing_to_write_in(format)
        try:
            if not self._span_rendered(format, place, operation, arguments):
                return False
        except OwnLinesNotWritten:
            # Format does not hold the block the edit names, such as code a realization's new context is not yet
            # written in: it fails for itself, and every other format writes the edit.
            return False
        spec = self if self._graph_node.type == "Spec" else self._spec
        if operation in _ADDED_KINDS and own_code:
            spec._blocks_imported_in(spec.change_file if own else place.file)
            self._read_from_code(spec.change_file if own else place.file, arguments["name"])
            for written in spec._graph_node.places.values():
                spec.lines_read_again(written)
        else:
            spec.lines_read_again(None if own else spec._other_place_in(format))
        return True

    def _blocks_imported_in(self, file: str) -> None:
        """Have file, the code this spec was just written in, import every name its blocks open, such as the context a
        block just added opens, which it may not import yet (*CodeBddModel* ``blocks_imported``): only the import's
        lines are written, every node below them moved by as many lines as they add."""
        node = self._graph_node
        texts = self.persisted_on.file_texts
        text = "".join(texts.of(Path(node.practice.reading.in_graph.source_root) / file))
        adapter = node.practice.formats.adapter_class(Format.from_extension(Path(file).suffix).name)
        imported = adapter().blocks_imported(text)
        if imported == text:
            return
        place = None if node.source.file == file else next((each for each in node.places.values() if each.file == file), None)
        NodeLines(node, texts, place).rewrite_file(imported)

    def _read_from_code(self, file: str, name: str) -> None:
        """Have the block called name, just added, read from file, the code it is now written in, where it was read from
        the realization it was added through: a spec written in both is read from its code, as a read of both reads it."""
        in_graph = self._graph_node.practice.reading.in_graph
        path = f"{self._graph_node.path}/{Name(name).kebab}"
        added = self._read_at(path)
        parts = self._graph_node.practice.reading.parts_as_read(file)
        line = parts.line_at(path) if parts is not None else None
        if added is None or line is None or added.source.file == file:
            return
        MovedInGraph(in_graph, added.source.file).removed(path)
        MovedInGraph(in_graph, file).added_at(line, self._graph_node)
        self._graph_node.practice.reading.block_taken(file, path)

    def lines_read_again(self, place: Location | None = None) -> Any:
        """Give every block this holder holds the lines the adapter of a file's format reads them at there now, once an
        edit wrote this holder's own lines there: its span alone read, numbered from its first line, each block of the
        graph found by its path under its parent; answer the holder as read, none when its lines write none or it has
        no place in the file, or is placed at no line of it (``span_lines_read``). The file is place's, by default
        the file its tools named it by."""
        node = self._graph_node
        file = place.file if place is not None else self.change_file
        # Its place as the write left it, which gave it the span its render wrote.
        at = next((each for each in node.places.values() if each.file == file), None)
        lines = self.span_lines_read(self.persisted_on.file_texts, at) if at is not None else None
        if lines is None:
            return None
        adapter = node.practice.formats.adapter_class(Format.from_extension(Path(file).suffix).name)
        read = self.span_read(lines.text, adapter, at.line)
        if read is not None:
            # A spec stands for its whole file, from the line that names it.
            whole = not isinstance(read, BehaviorNode)
            start, end = (at.line, len(self.persisted_on.file_texts.of(Path(node.practice.reading.in_graph.source_root) / file))) if whole else (read.line, read.end_line)
            _placed(node, file, start, end)
            _lines_given(node.practice.reading.in_graph.edge_index, node, read, file)
        return read


# The kind of block each edit that adds one adds, as a block's reader names it.
_ADDED_KINDS = {"new_description": "description", "new_context": "context", "new_observation": "it"}
# The edit that moves a block under another, which the spec holding both renders.
_MOVE_UNDER = "move_under"
# The edit the block holding a block makes for each of the block's edits it renders (*HoldsBlocks* ``span_edited``).
_HOLDER_EDITS = {"move_before": "move", "remove": "take_out", _MOVE_UNDER: _MOVE_UNDER, **{edit: edit for edit in _ADDED_KINDS}}


def _gaps_kept(read: Any, at: int, added: bool) -> None:
    """Keep the blank lines read, a holder as a code file's adapter read it, laid each block it holds out with
    (``read_gaps``, by place) with that block, once a block is added at place at, or the one there taken out: every
    other block keeps its own. A block added takes the gap of the block it goes before, the first place keeping its
    own, and the block after a first taken out takes the first place's. A block added after them all is laid out as a
    render lays one out past those read, and a holder read from no code file has no gaps to keep."""
    gaps = list(getattr(read, "read_gaps", ()))
    if at >= len(gaps):
        return
    if added:
        read.read_gaps = [gaps[0], *gaps[1:2]] + gaps[1:] if at == 0 else [*gaps[:at], gaps[at], *gaps[at:]]
    else:
        read.read_gaps = [gaps[0], *gaps[2:]] if at == 0 else [*gaps[:at], *gaps[at + 1 :]]


def holder_edit_written(holder: HoldsBlocks, format: str, change: NodeChange) -> bool:
    """Whether holder, the block that makes change, wrote it in format over its place there (*HoldsBlocks*
    ``written_in``)."""
    return holder.written_in(format, _HOLDER_EDITS[change.operation], _holder_arguments(change))


def _holder_path(change: NodeChange) -> str:
    """The path of the block that makes change: the one it was made on for an addition, the spec for a move under
    another block, else the one holding the block it names."""
    if change.operation in _ADDED_KINDS:
        return change.node_path
    return change.node_path.split("/", 1)[0] if change.operation == _MOVE_UNDER else change.node_path.rsplit("/", 1)[0]


def _holder_arguments(change: NodeChange) -> dict[str, str]:
    """The arguments of the edit the holder makes for change, each block named by its path: the block moved and the
    one it goes before, with the one it goes under for a move there, the block taken out, or the name of the block
    added under the holder with the one it goes before."""
    if change.operation == "move_before":
        return {"path": change.node_path, "before_path": change.arguments["other"]}
    if change.operation == _MOVE_UNDER:
        return {"path": change.node_path, "parent": change.arguments["parent"], "before": change.arguments.get("before", "")}
    if change.operation == "remove":
        return {"path": change.node_path}
    return {"name": change.arguments["name"], "before": change.arguments.get("before", "")}


def _block_read_at(spec: Any, path: str) -> Any:
    """The block at path, its spec's path first, of spec as a format's adapter read it; none when it holds none."""
    found = spec
    for name in path.split("/")[1:]:
        found = next((block for block in found.held_blocks() if _at_path(block, name)), None) if isinstance(found, HoldsBlocks) else None
    return found


def _at_path(block: Any, path: str) -> bool:
    """Whether block, as a format's adapter read it, is the block path ends with."""
    return Name(block.name).kebab == path.rsplit("/", 1)[-1]


def _holding(node: Node, practice: Any, file: str) -> HoldsBlocks:
    """The spec, describe or context node is, as a node its edits render, named by file: the graph's own object, else
    one of its kind standing on the plain node a graph built in a worker or loaded from its saved JSON holds."""
    if isinstance(node, HoldsBlocks):
        return node
    kind = {"Description": Description, "Context": Context}.get(node.type) or practice.formats.adapter_class(Format.from_extension(Path(file).suffix).name)
    return kind.from_graph_node(node, practice, file)


def _lines_given(edges: Any, held: Node, read: Any, file: str) -> None:
    """Give each block the graph holds straight under held, and under it, the lines read, the whole of file as its
    format's adapter reads it, writes the block of its path at."""
    for child in read.children_blocks() if isinstance(read, BehaviorNode) else read.held_blocks():
        path = f"{held.path}/{Name(child.name).kebab}"
        found = next((each for each in edges.direct_children(held) if each.path == path and each.source is not None), None)
        if found is None:
            continue
        _placed(found, file, child.line, child.end_line)
        _lines_given(edges, found, child, file)


def _placed(node: Node, file: str, start: int, end: int) -> None:
    """Place node at lines start to end of file: its own lines when it is read from file, else its place there."""
    if node.source.file != file:
        node.written_at(Location(file, start, end))
        return
    node.source.start_line, node.source.end_line = start, end
    if isinstance(node, BehaviorNode):
        node.line, node.end_line = start, end


class DescribeBlock(HoldsBlocks, BehaviorNode):
    """A describe or a context: a block that holds contexts and observations, each added through it."""

    def __init__(self, name: str, sequential_order: int = 1) -> None:
        super().__init__(name=name, sequential_order=sequential_order)
        # The heading level a realization or sketch writes it at, which a render of it alone writes it at again; none
        # for a block read from code.
        self.heading_depth = 0
        self.contexts = ModelChildren(self, "contexts")
        # Spec code often puts `it` straight under the outermost describe.
        self.observations = ModelChildren(self, "observations")

    def add_child(self, kind: str, name: str, order: int | None = None) -> "Context | Observation":
        """A new context (kind ``context``) or observation (kind ``it``) named name, added under this block. order is
        its place among this block's children as its file has them; by default it comes after every child it has."""
        order = order or len(self.contexts) + len(self.observations) + 1
        if kind == "it":
            observation = Observation(name, order)
            self.observations.append(observation)
            return observation
        context = Context(name, order)
        self.contexts.append(context)
        return context

    def held_blocks(self) -> list:
        return self.children_in_order()

    def hold_blocks(self, blocks: list) -> None:
        for order, block in enumerate(blocks, start=1):
            block.sequential_order = order
        self.contexts.refill([block for block in blocks if isinstance(block, Context)])
        self.observations.refill([block for block in blocks if isinstance(block, Observation)])

    def children_in_order(self) -> "list[Context | Observation]":
        """Its contexts and observations in the order its file has them, which every format writes them in. Children
        built with no place of their own keep the observations above the contexts."""
        return sorted(self.children_blocks(), key=lambda child: (child.sequential_order, isinstance(child, DescribeBlock)))


# What a describe and a context each hold, and what a context added to either is.
_HELD_KINDS: dict[str, dict[str, type]] = {"Context": {}, "Observation": {}}
_NESTED = "A describe nested in another is a context of it, written as its language writes one."


@agent_toolset
class Description(DescribeBlock):
    _semantic_type_name = "Description"
    _belongs = {("Context", "Description"), ("Observation", "Description"), ("Description", "Spec")}
    graph_facts = (*DescribeBlock.graph_facts, ALIGNS_WITH.fact)
    child_kinds = _HELD_KINDS
    # The schema facts no node tool edits, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    facts_not_edited = {"belongsTo": "a top describe is the subject its spec file is written for, with that file's imports and fixtures; its file moves it, by spec.move_to"}
    editable_links = {ALIGNS_WITH.relation: ALIGNS_WITH}
    tool_details = {"new_context": _NESTED, "unlink": "A describe left with no link aligns with the class its words name."}

    def __init__(self, name: str, sequential_order: int = 1) -> None:
        super().__init__(name, sequential_order)
        # Its links to the class it describes, as its file writes them under its opening line.
        self.class_links: List[str] = []

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> Description:
        """Call this describe name: its own lines rendered again by its format's adapter, and the knowledge graph calls
        it name; answer it (``BehaviorNode.renamed_block``)."""
        return self.renamed_block(name)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Description) -> Description:
        """Move this describe to just before other under the same parent, with every block under it, and answer it
        (``BehaviorNode.moved_block_before``)."""
        return self.moved_block_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Description:
        """Take this describe and every block under it out of its file and off the knowledge graph, and answer it
        (``BehaviorNode.removed_block``)."""
        return self.removed_block()


@agent_toolset
class Context(DescribeBlock):
    _semantic_type_name = "Context"
    _belongs = {("Observation", "Context"), ("Context", "Context"), ("Context", "Description")}
    child_kinds = _HELD_KINDS
    movable_under = ("Description", "Context")
    tool_details = {"new_context": _NESTED}

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> Context:
        """Call this context name: its own lines rendered again by its format's adapter, and the knowledge graph calls
        it name; answer it (``BehaviorNode.renamed_block``)."""
        return self.renamed_block(name)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Context) -> Context:
        """Move this context to just before other under the same parent, with every block under it, and answer it
        (``BehaviorNode.moved_block_before``)."""
        return self.moved_block_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Context:
        """Take this context and every block under it out of its file and off the knowledge graph, and answer it
        (``BehaviorNode.removed_block``)."""
        return self.removed_block()


@agent_toolset
class Observation(BehaviorNode):
    _semantic_type_name = "Observation"
    graph_facts = (*BehaviorNode.graph_facts, SPECIFIES.fact)
    movable_under = ("Description", "Context")
    editable_links = {SPECIFIES.relation: SPECIFIES}
    # The schema facts no node tool edits, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    facts_not_edited = {
        "demonstrates": "derived: read from the classes its body reaches",
        "invokes": "derived: read from the calls its body makes",
    }

    def __init__(self, name: str, sequential_order: int = 1, graph: Graph | None = None) -> None:
        super().__init__(name=name, sequential_order=sequential_order, graph=graph)
        # Its links to the scenario it makes executable, as its file writes them under its opening line.
        self.scenario_links: List[str] = []
        self.call_graph = CallGraph()
        self.surface_lines: List[str] = []
        self.body = CodeBody()

    def own_lines(self, span: str) -> tuple[str, int]:
        """An observation holds every line of its span: it has no child."""
        return span, self.line or 1

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> Observation:
        """Call this `it` name: its own lines rendered again by its format's adapter, its body as it was, and the
        knowledge graph calls it name; answer it (``BehaviorNode.renamed_block``)."""
        return self.renamed_block(name)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Observation) -> Observation:
        """Move this `it` to just before other under the same parent, and answer it (``BehaviorNode.moved_block_before``)."""
        return self.moved_block_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Observation:
        """Take this `it` out of its file and off the knowledge graph, and answer it (``BehaviorNode.removed_block``)."""
        return self.removed_block()
