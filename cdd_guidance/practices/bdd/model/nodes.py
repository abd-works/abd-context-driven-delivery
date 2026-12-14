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
from harness.graph.persistent_node import OwnLinesNotWritten, persisted
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import mcp
from harness.graph.graph import Graph, Node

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
        holder_path = change.node_path if change.operation in _ADDED_KINDS else change.node_path.rsplit("/", 1)[0]
        holder = next((each for each in practice.reading.in_graph.nodes_at_path(holder_path) if each.source is not None), None)
        if holder is None:
            return False
        return _holding(holder, practice, change.file).written_in(format, _HOLDER_EDITS[change.operation], _holder_arguments(change))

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
        """Make operation's edit on read, this block as its format's adapter read it: a rename calls it its new name."""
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

    def block_added(self, operation: str, name: str) -> Node:
        """Render this holder with a new context (operation ``new_context``) or `it` (``new_observation``) called name
        after every block it holds, and answer the graph's new node, read from its lines: the block the graph holds under
        this holder at the last lines of the file the edit was written in."""
        self.rendered(operation, name=name)
        edges = self._graph_node.practice.reading.in_graph.edge_index
        return max((each for each in edges.direct_children(self._graph_node) if each.source is not None and each.source.file == self.change_file), key=lambda each: each.source.start_line)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this holder as its format's adapter read it: a block taken out, moved before
        another, or a new context or `it` added after every block it holds."""
        blocks = read.held_blocks()
        named = [block for block in blocks if _at_path(block, arguments.get("path", ""))]
        if operation in ("take_out", "move") and not named:
            raise OwnLinesNotWritten(self, operation)
        rest = [block for block in blocks if block not in named]
        if operation == "take_out":
            read.hold_blocks(rest)
        elif operation == "move":
            at = next((index for index, block in enumerate(rest) if _at_path(block, arguments["before_path"])), None)
            if at is None:
                raise OwnLinesNotWritten(self, operation)
            read.hold_blocks([*rest[:at], *named, *rest[at:]])
        elif operation in _ADDED_KINDS:
            read.add_child(_ADDED_KINDS[operation], arguments["name"])
        else:
            super().span_edited(read, operation, arguments)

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
            self._added_taken(self.lines_read_again(), operation)
            return
        if operation not in taken:
            super().span_taken(moved, operation, arguments)
            return
        if not taken[operation]():
            raise OwnLinesNotWritten(self, operation)
        self.lines_read_again()

    def _added_taken(self, read: Any, operation: str) -> None:
        """Have the knowledge graph take the block operation added after every block this holder holds, read is this
        holder as its lines now read: the part the file the edit was written in begins at the line that writes the
        last block read (*MovedInGraph* ``added_at``), under this holder."""
        blocks = read.children_blocks() if isinstance(read, BehaviorNode) else read.held_blocks() if read is not None else []
        in_graph = self._graph_node.practice.reading.in_graph
        if not blocks or MovedInGraph(in_graph, self.change_file).added_at(max(block.line for block in blocks), self._graph_node) is None:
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
        own = format == self.lines_format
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
        self.lines_read_again(place)
        return True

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
            _placed(node, file, read.line, read.end_line)
            _lines_given(node.practice.reading.in_graph.edge_index, node, read, file)
        return read


# The edit the block holding a block makes for each of the block's edits it renders (*HoldsBlocks* ``span_edited``).
_HOLDER_EDITS = {"move_before": "move", "remove": "take_out", "new_context": "new_context", "new_observation": "new_observation"}


def _holder_arguments(change: NodeChange) -> dict[str, str]:
    """The arguments of the edit the holder makes for change, each block named by its path: the block moved and the
    one it goes before, the block taken out, or the name of the block added under the holder."""
    if change.operation == "move_before":
        return {"path": change.node_path, "before_path": change.arguments["other"]}
    if change.operation == "remove":
        return {"path": change.node_path}
    return {"name": change.arguments["name"]}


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


# The kind of block each edit that adds one adds, as a block's reader names it.
_ADDED_KINDS = {"new_context": "context", "new_observation": "it"}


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

    def context_added(self, name: str) -> Context:
        """Add a context called name under this block and answer it: this block rendered again by its format's adapter
        with the context after every block it holds (*HoldsBlocks* ``block_added``)."""
        return self.block_added("new_context", name)

    def observation_added(self, name: str) -> DescribeBlock:
        """Add an `it` called name, such as `should drop the change`, to this block, and answer the block: this block
        rendered again by its format's adapter with the `it` after every block it holds (*HoldsBlocks*
        ``block_added``), in a realization in a fence of its own."""
        self.block_added("new_observation", name)
        return self

    def children_in_order(self) -> "list[Context | Observation]":
        """Its contexts and observations in the order its file has them, which every format writes them in. Children
        built with no place of their own keep the observations above the contexts."""
        return sorted(self.children_blocks(), key=lambda child: (child.sequential_order, isinstance(child, DescribeBlock)))


@agent_toolset
class Description(DescribeBlock):
    _semantic_type_name = "Description"
    _belongs = {("Context", "Description"), ("Observation", "Description"), ("Description", "Spec")}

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

    @mcp
    @agent_tool
    @persisted
    def new_context(self, name: str) -> Context:
        """Add a context called name under this describe, after every block under it, and answer it
        (``DescribeBlock.context_added``)."""
        return self.context_added(name)

    @mcp
    @agent_tool
    @persisted
    def new_observation(self, name: str) -> Description:
        """Add an `it` called name to this describe, and answer the describe (``DescribeBlock.observation_added``)."""
        return self.observation_added(name)


@agent_toolset
class Context(DescribeBlock):
    _semantic_type_name = "Context"
    _belongs = {("Observation", "Context"), ("Context", "Context"), ("Context", "Description")}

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

    @mcp
    @agent_tool
    @persisted
    def new_context(self, name: str) -> Context:
        """Add a context called name under this context, after every block under it, and answer it
        (``DescribeBlock.context_added``)."""
        return self.context_added(name)

    @mcp
    @agent_tool
    @persisted
    def new_observation(self, name: str) -> Context:
        """Add an `it` called name to this context, and answer the context (``DescribeBlock.observation_added``)."""
        return self.observation_added(name)


@agent_toolset
class Observation(BehaviorNode):
    _semantic_type_name = "Observation"
    # The schema facts no node tool edits, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    facts_not_edited = {
        "demonstrates": "derived: read from the classes its body reaches",
        "invokes": "derived: read from the calls its body makes",
    }

    def __init__(self, name: str, sequential_order: int = 1, graph: Graph | None = None) -> None:
        super().__init__(name=name, sequential_order=sequential_order, graph=graph)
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
