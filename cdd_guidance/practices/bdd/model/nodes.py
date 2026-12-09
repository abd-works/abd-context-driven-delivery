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
from harness.graph.heading_node_lines import without_blank_end
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_lines import NodeLines
from harness.graph.node_names import NodeNames
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode, persisted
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


class BehaviorNode(CodeReadWith):
    """A describe-tree node read from spec code (*CodeReadWith*). Knows its own source lines and loads the facts BDD
    rules read. Its code holds its own lines, as a markdown file holds its headings, so each edit is written there as
    the edit is made (``code_holds_own_lines``): rendered through its format's adapter over its own span, the one block a
    render of the whole spec would write (``PersistentNode.rendered``), and taken by the graph from there."""

    graph_facts = ("expect_count", "has_implementation", "private_probe")
    code_holds_own_lines = True
    # The edits a block writes by rendering itself through its format's adapter over its own span.
    rendered_edits: tuple[str, ...] = ("rename",)

    def __init__(self, name: str, sequential_order: int = 1, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.line = 0
        self.end_line = 0
        # The block its language opened it as, such as `describe` or `it`, which a rename opens it as again.
        self.opened_as = ""
        # The format's model that read it standing alone, which renders it again; none for a block read in a whole spec.
        self.read_in: Any = None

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
        """Move this block to just before other, a block under the same parent: in a spec's code, the block holding both
        rendered again by its format's adapter with the two in their new order (*HoldsBlocks* ``block_moved``); in a
        realization's markdown, its heading and every block headed under it (``PersistentNode.moved_before``)."""
        if not Format(self.lines_format).is_code:
            return self.moved_before(other)
        if self._holder_node is not other._graph_node.practice.reading.in_graph.edge_index.direct_parent(other._graph_node):
            raise OwnLinesNotWritten(self, "move_before")
        self._holder.block_moved(self, other)
        return self

    def removed_block(self) -> BehaviorNode:
        """Take this block and every block under it out: in a spec's code, the block holding it rendered again by its
        format's adapter without it (*HoldsBlocks* ``block_taken_out``); in a realization's markdown, its heading and every
        block headed under it (``PersistentNode.removed``)."""
        if not Format(self.lines_format).is_code:
            return self.removed()
        self._holder.block_taken_out(self)
        return self

    @property
    def _holder_node(self) -> Node | None:
        node = self._graph_node
        return node.practice.reading.in_graph.edge_index.direct_parent(node)

    @property
    def _holder(self) -> HoldsBlocks:
        """The spec, describe or context this block is held in, as a node its edits render: the graph's own object,
        else one of its kind standing on the plain node a graph built in a worker or loaded from its saved JSON holds."""
        node, parent = self._graph_node, self._holder_node
        if isinstance(parent, HoldsBlocks):
            return parent
        if parent is None:
            raise OwnLinesNotWritten(self, "hold")
        kind = {"Description": Description, "Context": Context}.get(parent.type) or node.practice.formats.adapter_class(self.lines_format)
        return kind.from_graph_node(parent, node.practice, self.change_file)

    def span_lines(self, texts: FileTexts, place: Location | None) -> NodeLines:
        """Its block in its format's file, at place, else the lines it is read from."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: Any) -> BehaviorNode | None:
        """The block lines write, read standing alone by a model of adapter, its format's (``block_read``)."""
        return adapter().block_read(lines)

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

    def held_blocks(self) -> list:
        """The blocks held straight in it, in the order its file writes them."""
        raise NotImplementedError

    def hold_blocks(self, blocks: list) -> None:
        """Hold blocks straight in it, in that order, which a render writes them in."""
        raise NotImplementedError

    def block_taken_out(self, block: BehaviorNode) -> None:
        """Render this holder without block, and have the graph drop block and every block under it."""
        self.rendered("take_out", block=block.name, path=block.graph_path)

    def block_moved(self, block: BehaviorNode, before: BehaviorNode) -> None:
        """Render this holder with block just before before, and have the graph hold them so."""
        self.rendered("move", block=block.name, path=block.graph_path, before=before.name, before_path=before.graph_path)

    def block_added(self, operation: str, name: str) -> Node:
        """Render this holder with a new context (operation ``new_context``) or `it` (``new_observation``) called name
        after every block it holds, and answer the graph's new node, read from its lines."""
        path = f"{self.graph_path}/{Name(name).kebab}"
        self.rendered(operation, name=name, path=path)
        return next(each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if each.source is not None and each.source.file == self.change_file)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this holder as its format's adapter read it: a block taken out, moved before
        another, or a new context or `it` added after every block it holds."""
        blocks = read.held_blocks()
        named = [block for block in blocks if block.name == arguments.get("block")]
        if operation in ("take_out", "move") and not named:
            raise OwnLinesNotWritten(self, operation)
        rest = [block for block in blocks if block not in named]
        if operation == "take_out":
            read.hold_blocks(_blank_leads_in_place(blocks, rest))
        elif operation == "move":
            at = next((index for index, block in enumerate(rest) if block.name == arguments["before"]), None)
            if at is None:
                raise OwnLinesNotWritten(self, operation)
            read.hold_blocks(_blank_leads_in_place(blocks, [*rest[:at], *named, *rest[at:]]))
        elif operation in _ADDED_KINDS:
            read.add_child(_ADDED_KINDS[operation], arguments["name"])
        else:
            super().span_edited(read, operation, arguments)

    def span_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take operation's edit as a read of the lines just written gives it: the block taken
        out dropped, the block moved held before the other with every block under this holder at the lines the adapter
        now reads it at (``lines_read_again``), the block added read from the file."""
        taken = {
            "take_out": lambda: moved.removed(arguments["path"]),
            "move": lambda: moved.made(arguments["path"], arguments["before_path"]),
            **dict.fromkeys(_ADDED_KINDS, lambda: moved.added(arguments["path"], self.graph_path)),
        }
        if operation not in taken:
            super().span_taken(moved, operation, arguments)
            return
        if not taken[operation]():
            raise OwnLinesNotWritten(self, operation)
        if operation == "move":
            self.lines_read_again()

    def lines_read_again(self) -> None:
        """Give this holder, and each block under it, the lines its format's adapter reads it at from its first line
        now, once an edit wrote them elsewhere in it, as a move does, which may write a block past the holder's last
        line as the graph held it: each block of the graph found by its path under its parent."""
        node = self._graph_node
        texts = self.persisted_on.file_texts
        start = node.source.start_line
        written = len(texts.of(Path(node.practice.reading.in_graph.source_root) / node.source.file))
        lines = self.span_lines(texts, Location(node.source.file, start, written))
        read = self.span_read(lines.text, node.practice.formats.adapter_class(self.lines_format))
        if read is None:
            return
        if isinstance(read, BehaviorNode):
            node.source.end_line = start - 1 + read.end_line
        _lines_given(node.practice.reading.in_graph.edge_index, node, read, start - 1)


def _blank_leads_in_place(before: list, after: list) -> list:
    """after, the blocks of a holder once an edit took one out or moved one, each block at a place written with only
    blank lines above it given the blank lines above the block at that place before, as a whole render lays them out:
    the space between blocks stays where it was while the blocks move through it."""
    leads = [_blank_lead(block) for block in before]
    for place, block in enumerate(after):
        if place < len(leads) and leads[place] is not None and _blank_lead(block) is not None:
            block.written.lead = leads[place]
    return after


def _blank_lead(block: Any) -> list[str] | None:
    """The lines a block was read with above it, when they are all blank; none for a block read with words above it,
    or read with no lines of its own."""
    written = getattr(block, "written", None)
    lead = written.lead if written is not None else None
    return lead if lead is not None and not any(line.strip() for line in lead) else None


# The kind of block each edit that adds one adds, as a block's reader names it.
_ADDED_KINDS = {"new_context": "context", "new_observation": "it"}


def _lines_given(edges: Any, held: Node, read: Any, before: int) -> None:
    """Give each block the graph holds straight under held, and under it, the lines read writes the block of its path
    at, counted after line before of the file."""
    for child in read.children_blocks() if isinstance(read, BehaviorNode) else read.held_blocks():
        path = f"{held.path}/{Name(child.name).kebab}"
        found = next((each for each in edges.direct_children(held) if each.path == path and each.source is not None and each.source.file == held.source.file), None)
        if found is None:
            continue
        found.source.start_line, found.source.end_line = before + child.line, before + child.end_line
        if isinstance(found, BehaviorNode):
            found.line, found.end_line = found.source.start_line, found.source.end_line
        _lines_given(edges, found, child, before)


class DescribeBlock(HoldsBlocks, BehaviorNode):
    """A describe or a context: a block that holds contexts and observations, each added through it."""

    rendered_edits = ("rename", "new_context", "new_observation")

    def __init__(self, name: str, sequential_order: int = 1) -> None:
        super().__init__(name=name, sequential_order=sequential_order)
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
        """Add a context called name under this block and answer it: in a spec's code, this block rendered again by its
        format's adapter with the context after every block it holds (*HoldsBlocks* ``block_added``); in its
        realization's markdown, its heading one level below this block's, after every block under it
        (``PersistentNode.put_under``)."""
        if Format(self.lines_format).is_code:
            return self.block_added("new_context", name)
        level = self._own_heading_lines("add").level
        return self.put_under([f"{'#' * (level + 1)} {name}"], f"{self.graph_path}/{Name(name).kebab}")

    def observation_added(self, name: str) -> DescribeBlock:
        """Add an `it` called name, such as `should drop the change`, to this block, and answer the block: in a spec's
        code, this block rendered again by its format's adapter with the `it` after every block it holds (*HoldsBlocks*
        ``block_added``); in its realization's markdown, in a fence of its own after the lines it holds itself and
        before the first block headed under it (``PersistentNode.put_in``)."""
        if Format(self.lines_format).is_code:
            self.block_added("new_observation", name)
            return self
        own = len(without_blank_end(self._own_heading_lines("add").text))
        self.put_in(own, ["", "```", f"it {name}", "```"], f"{self.graph_path}/{Name(name).kebab}")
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
