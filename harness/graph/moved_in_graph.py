"""MovedInGraph. An edit of a practice's nodes made on the session's knowledge graph as their own lines were written:
a move, a removal, a rename, a field given, without reading any file again. A practice whose reading records more
than its parts under each other, such as the Stories practice's steps and examples, builds on it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from harness.graph.file_lines import text_at
from harness.graph.model_node import schema_sync_paused
from harness.graph.node_names import NodeNames
from harness.graph.saved_graph import FactValue
from harness.markdown.markdown import MarkdownText

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

# The edge a file's File node holds each node read from it by.
_FILE_HOLDS = "holds"
# The back-edge a node belongs to its parent by.
_BELONGS_TO = "belongsTo"
# The fact a markdown file's File node keeps the lines of each of its headings in.
_SECTIONS_FACT = "sections"
_CHILD_COUNT_FACT = "child_count"


def _written_within(part: Node, node: Node) -> bool:
    """Whether part is written within node's own lines of the same file. A node whose lines were all taken out of the
    file stands on the line they were taken from and ends on the line above it, its parts on that same line
    (``node_lines._replaced``), so it holds the parts on its first line."""
    held, within = part.source, node.source
    if held is None or within is None or held.file != within.file or not held.start_line:
        return False
    start = within.start_line or 0
    return start <= held.start_line <= max(within.end_line or 0, start)


def _own_id(node: Node) -> str:
    """What node's graph id says after its practice, its type and its file, such as ``Book List.Filters`` of a region."""
    return node.node_id.split(":", 3)[-1]


class PartsAsRead(Protocol):
    """*PartsAsRead* is one file of a practice as it reads now, by itself, once an edit put a new node's lines in it:
    the part its read writes whose own lines begin at a line, and that part recorded under a node of the graph as a
    read of the file records it. A practice's reading makes it (``PracticeReading.parts_as_read``), so *MovedInGraph*
    takes an addition without reading every file linked with the file again."""

    def part_at_line(self, line: int) -> Any | None:
        """The part the file writes whose own lines begin at line, such as a class's card at its heading or a member at
        the line that declares it; none when no part begins there."""

    def recorded(self, part: Any, parent: Node) -> None:
        """Record part, a part of the file as it now reads, under parent, a node of the graph, as a read records it."""


class MovedInGraph:
    """*MovedInGraph* is an edit to one file of a practice made on what the knowledge graph holds of it, once the node's
    own lines were written (*NodeLines*), which moved every line the graph names in the file: a move puts the node's
    edges before the other node's, under its parent, a removal drops the node and the nodes under it, a rename calls it
    by its new name, a field given sets the fact, and each parent's count of children is counted again. Reading the
    file again reads every file linked with it, which on a real story map takes a minute, while an edit changes only
    one node."""

    # The kinds of edge a practice holds a node's parts by, which a removal drops with it; none for every direct edge.
    under_kinds: tuple[str, ...] = ()
    # The kinds of edge two parents may hold one child by, such as an example two scenarios share.
    shared_kinds: frozenset[str] = frozenset()
    # The kind of edge a parent's count of children counts; none for a practice that keeps no such count.
    children_counted_by: str = ""

    def __init__(self, nodes: PracticeNodes, file: str) -> None:
        self._nodes = nodes
        self._file = file
        self._names = NodeNames(nodes)

    def made(self, moved: str, before: str) -> bool:
        """Make the move of the node at path moved to just before the node at path before: among its parent's children
        of its own kind of edge where other hangs by another kind, such as a value object moved before its aggregate's
        root (``_moved_in_kind``), and among the nodes the file holds with every node written within its lines, as a
        read of the file gives them; whether the graph held both, read from this file, and so took the move."""
        child, other = self._read_here(moved), self._read_here(before)
        if child is None or other is None:
            return False
        index = self._nodes.edge_index
        parents = {index.direct_parent(child), index.direct_parent(other)}
        edge = index.direct_edge(child)
        if edge is None or not self._moved_in_kind(edge.kind, child, other):
            return False
        for part in sorted(self._read_here_under(child), key=lambda each: each.source.start_line or 0):
            index.move_before(_FILE_HOLDS, part, other)
        for parent in parents - {None}:
            self._count_children_of(parent)
        self._tree_placed_again()
        return True

    def made_under(self, moved: Node, parent: Node, before: Node | None = None) -> None:
        """Make the move of moved, read from this file, under parent, once its lines were moved there: its edge, of the
        kind it has, taken from the parent it left to parent, just before before's, or last when none, with the edge it
        belongs to its parent by; it and every node under it called by the id a read gives them under parent, and put
        among the nodes the file holds where their lines now are; and each parent's count of children counted again. Each
        is the same node as before, so every link to one is kept and its path follows its place."""
        index = self._nodes.edge_index
        edge, left = index.direct_edge(moved), index.direct_parent(moved)
        under = self._read_here_under(moved)
        if before is None or not self._moved_in_kind(edge.kind, moved, before):
            index.move_last_under(edge.kind, moved, parent)
        if left is not parent:
            self._belongs_under(moved, left, parent)
            self._called_under(under, left, parent)
        self._held_under(under, parent, before)
        self._holders_end_on(moved, parent)
        for counted in (parent,) if left is parent else (left, parent):
            self._count_children_of(counted)
        self._tree_placed_again()

    def _held_under(self, nodes: list[Node], parent: Node, before: Node | None) -> None:
        """Put nodes, just moved under parent, together among the nodes the file's File node holds, in the order it held
        them: just before before, else just after the last node it holds of parent and the nodes under it, as a read of
        the file, which takes each node with those under it, gives them."""
        held = self._nodes.file_node(self._file)
        if held is None:
            return
        index, moved = self._nodes.edge_index, {id(node) for node in nodes}
        order = [edge.child for edge in index.from_parent(_FILE_HOLDS, held)]
        staying = [node for node in order if id(node) not in moved]
        following = before
        if before is None:
            under = {id(node) for node in self._read_here_under(parent)}
            last = max((at for at, node in enumerate(staying) if id(node) in under), default=len(staying) - 1)
            following = staying[last + 1] if last + 1 < len(staying) else None
        for node in (each for each in order if id(each) in moved):
            if following is None:
                index.move_last_under(_FILE_HOLDS, node, held)
            else:
                index.move_before(_FILE_HOLDS, node, following)

    def _belongs_under(self, moved: Node, left: Node, parent: Node) -> None:
        """Have moved belong to parent, where its back-edge said it belongs to left."""
        back = [edge for edge in self._nodes.edge_index.from_parent(_BELONGS_TO, moved) if edge.child is left]
        if back:
            self._nodes.edge_index.drop_edges(back)
            self._nodes.graph.edges.relate(_BELONGS_TO, moved, parent)

    def _called_under(self, nodes: list[Node], left: Node, parent: Node) -> None:
        """Call each of nodes, moved from under left to under parent, by the id a read gives it there: a practice whose
        ids spell the nodes above, such as UX's ``screen.region.control``, has left's part of it replaced by parent's;
        any other id is kept."""
        was, now = f"{_own_id(left)}.", f"{_own_id(parent)}."
        renamed = [(node, f"{node.node_id[:-len(_own_id(node))]}{now}{_own_id(node)[len(was):]}") for node in nodes if _own_id(node).startswith(was)]
        for node, _ in renamed:
            self._nodes.release(node)
        for node, node_id in renamed:
            node.node_id = node_id
            self._nodes.hold(node)

    def _moved_in_kind(self, kind: str, child: Node, other: Node) -> bool:
        """Move child's edge of kind to just before other's; where other hangs by another kind, before the first sibling
        of kind written at or after other in this file, else after the last of them, under other's parent, as a read of
        the file orders the siblings of one kind. Whether child's edge was there."""
        index = self._nodes.edge_index
        if index.move_before(kind, child, other):
            return True
        parent = index.direct_parent(other)
        if parent is None:
            return False
        following = [edge.child for edge in index.from_parent(kind, parent) if edge.child is not child and self._is_read_here(edge.child) and edge.child.source.start_line >= other.source.start_line]
        if following:
            return index.move_before(kind, child, min(following, key=lambda sibling: sibling.source.start_line))
        return index.move_last_under(kind, child, parent)

    def removed(self, path: str) -> bool:
        """Make the removal of the node at path, as its lines were taken out (*NodeLines*): it
        and every node under it read from this file dropped, with every edge of every practice joining one of them, every
        line the graph names in the file after them moved up, and its parent's count of children counted again; a node
        under it read from another file, such as a scenario of its scenarios file, keeps what that file says. Whether
        the graph held it, read from this file, and so took the removal."""
        node = self._read_here(path)
        if node is None:
            return False
        self._removed(node)
        return True

    def _removed(self, node: Node) -> None:
        """Make the removal of node, read from this file, as ``removed`` makes it."""
        parent = self._nodes.edge_index.direct_parent(node)
        self._drop(self._read_here_under(node))
        self._file_dropped_when_empty()
        if parent is not None:
            self._count_children_of(parent)
        self._tree_placed_again()

    def _file_dropped_when_empty(self) -> None:
        """Drop the practice's node of this file once it holds no node read from it, as a read of a file that writes
        none of the practice's nodes makes none (*Graph* ``_contain_in_its_file``)."""
        held = self._nodes.file_node(self._file)
        if held is None or self._nodes.edge_index.leaving(held):
            return
        self._drop([held])

    def read_again(self, node: Node, parent: Node) -> bool:
        """Make an edit of node's own lines, read from this file, that changes what kind of node a read makes of them,
        such as a class card marked a value object where it was an entity: node and every node under it dropped as a
        removal drops them (``_removed``), and the part the file now begins at node's first line taken under parent
        as an addition takes it (``added_at``); whether the graph took it."""
        line = node.source.start_line
        self._removed(node)
        return self.added_at(line, parent) is not None

    def parts_read_again(self, node: Node, kinds: tuple[str, ...]) -> bool:
        """Make an edit of node's own lines, read from this file, that changes its parts of kinds, such as a member
        taken off or renamed in the code that declares a class: each such part under node read from this file dropped
        with what is under it, as a removal drops it, and each part the file as it now reads begins within node's lines
        where the graph holds no node read from this file taken under node, as an addition takes it, in the order of
        their lines, before the parts another file gives node that followed them; node itself, and what the graph holds
        of it from other files, kept. Whether the practice reads additions and the file still begins node where the
        graph holds it, and so took it: in a file a person wrote lines above node in meanwhile, node's own first line
        stands among its lines, and node taken as a part of itself is a walk up its parents that never ends."""
        parts = self._nodes.root.practice.reading.parts_as_read(self._file)
        if parts is None or getattr(parts.part_at_line(node.source.start_line), "name", None) != node.name:
            return False
        dropped = [edge.child for edge in self._parts_of(node) if edge.child.type in kinds and self._is_read_here(edge.child)]
        following = self._following(node, dropped)
        self._removed_together(node, dropped)
        held = {each.source.start_line for each in self._read_here_under(node)}
        for line in range(node.source.start_line + 1, (node.source.end_line or node.source.start_line) + 1):
            taken = self.added_from(parts, line, node) if line not in held else None
            edge = self._nodes.edge_index.direct_edge(taken) if taken is not None else None
            if edge is not None and following.get(edge.kind) is not None:
                self._nodes.edge_index.move_before(edge.kind, taken, following[edge.kind])
        return True

    def _removed_together(self, node: Node, parts: list[Node]) -> None:
        """Make the removal of parts, node's parts read from this file, as ``_removed`` makes each, in one drop: every
        node under them read from this file dropped with the edges joining one, found by node, and node's count of
        children counted again once."""
        if not parts:
            return
        self._drop([each for part in parts for each in self._read_here_under(part)])
        self._file_dropped_when_empty()
        self._count_children_of(node)
        self._tree_placed_again()

    def _following(self, node: Node, parts: list[Node]) -> dict[str, Node | None]:
        """By each kind of edge node hangs parts by, the first child it hangs by that edge after the last of parts that
        another file gives it, which parts read again go before, as a read of this file puts them; none for a kind
        whose parts no other file's follow."""
        index = self._nodes.edge_index
        following: dict[str, Node | None] = {}
        for kind in {edge.kind for edge in map(index.direct_edge, parts) if edge is not None}:
            children = [edge.child for edge in index.from_parent(kind, node)]
            last = max(at for at, child in enumerate(children) if any(child is part for part in parts))
            following[kind] = next((child for child in children[last + 1:] if not self._is_read_here(child)), None)
        return following

    def _is_read_here(self, node: Node) -> bool:
        return node.source is not None and node.source.file == self._file

    def added_at(self, line: int, parent: Node) -> Node | None:
        """Make the addition of the node whose own lines were put in at line, under parent, as its lines were put in
        (*NodeLines*), which moved every line the graph names in the file after them down: the part the file as it now
        reads begins at line (*PartsAsRead* ``part_at_line``, from the practice's reading), recorded under parent as a
        read records it, then placed among the nodes the file holds and among its siblings (``_placed``); the graph's new node, none when the practice reads no
        additions or the file begins no new part at line."""
        parts = self._nodes.root.practice.reading.parts_as_read(self._file)
        return self.added_from(parts, line, parent) if parts is not None else None

    def added_from(self, parts: PartsAsRead, line: int, parent: Node) -> Node | None:
        """The part parts, the file as it now reads, begins at line recorded under parent and placed (``_placed``), for
        a caller that already read the file as it now reads to find line, so it is read once; the graph's new node, none
        when parts begins no part at line."""
        made = parts.part_at_line(line)
        if made is None:
            return None
        mark = self._nodes.holding_mark()
        with schema_sync_paused():
            parts.recorded(made, parent)
        node = next((node for node in self._nodes.held_since(mark) if self._is_read_here(node) and node.source.start_line == line), None)
        if node is not None:
            self._placed(node, parent)
        return node

    def _placed(self, node: Node, parent: Node) -> None:
        """Place node, just recorded under parent: among the nodes the file holds where its lines are, among its
        siblings, with each node holding it ending on its lines, its parent's count of children counted again and the
        file's heading sections read again."""
        self._place_among_held(node)
        self._place_among_siblings(node, parent)
        self._holders_end_on(node, parent)
        self._count_children_of(parent)
        self._tree_placed_again()

    def _drop(self, dropped: list[Node]) -> None:
        """Drop dropped from the graph, with every edge of any practice to or from one, found by node (#203). The tree of
        each other practice a dropped edge joined is placed again too, since a node there lists the nodes such edges led
        to under the group named for their kind, as a DDD class lists the steps that name it: left as it was, the tree
        listed a removed step whose edge was gone, and opening the class in the explorer failed (card 79d402375658)."""
        joined: dict[str, PracticeGuidance] = {}
        for practice_opened in self._nodes.graph.practices.opened.values():
            for edge in practice_opened.reading.in_graph.edge_index.drop_touching(dropped):
                joined.update((end.practice.key, end.practice) for end in (edge.parent, edge.child) if end.practice is not None)
        self._nodes.drop(dropped)
        joined.pop(self._nodes.root.practice.key, None)
        if joined:
            self._nodes.graph.practices.rebuild_trees(list(joined.values()))

    def kept_as_read(self, parents: list[Node]) -> None:
        """Keep the file's text, its heading sections, the order its nodes sit in under its File node and each of
        parents' count of children as the file now reads, and the tree with them, once the file was read again in place:
        a read of its links after then finds the files it now links to."""
        held = self._nodes.file_node(self._file)
        if held is not None:
            self._whole_file_kept(held)
            nodes = sorted((edge.child for edge in self._nodes.edge_index.from_parent(_FILE_HOLDS, held) if edge.child.source is not None and edge.child.source.start_line), key=lambda node: node.source.start_line)
            for at in range(len(nodes) - 2, -1, -1):
                self._nodes.edge_index.move_before(_FILE_HOLDS, nodes[at], nodes[at + 1])
        self._read_sections_of(self._file)
        for parent in parents:
            self._count_children_of(parent)
        self._tree_placed_again()

    def _whole_file_kept(self, held: Node) -> None:
        """Have the File node held stand for every line its file now holds, its text read again when next asked."""
        text = text_at(Path(self._nodes.source_root) / self._file)
        held.source.end_line = max(1, len(text.splitlines()))
        held.source.forget_text()

    def _took(self, parent: Node) -> bool:
        """Keep the file's heading sections and parent's count of children as the file now reads, and the tree with
        them; the addition was taken."""
        self._read_sections_of(self._file)
        self._count_children_of(parent)
        self._tree_placed_again()
        return True

    def renamed(self, names: dict[str, str]) -> bool:
        """Make the rename of each node at a path in names, as the files written for it now name it: every node at that
        path, read from any file (the map, a story's scenarios file, the thin slice), called by its new
        name under a graph id made anew, since the id ends in the name, and the heading sections of each file holding
        one read again. A rename writes no line more or fewer, so no other node moves; a name that breaks onto another
        line writes more, which only a read of the files takes. Whether the graph held a node at each path, no name
        breaks a line, and no other node already holds the new id, and so took the rename."""
        held = self._held_for_renames(names)
        if held is None:
            return False
        files = set()
        for path, nodes in held.items():
            for node in nodes:
                self._names.call(node, names[path])
                files.add(node.source.file if node.source is not None else "")
        for file in files - {""}:
            self._read_sections_of(file)
        self._tree_placed_again()
        return True

    def _held_for_renames(self, names: dict[str, str]) -> dict[str, list[Node]] | None:
        """The nodes the graph holds at each path in names; none when a name breaks onto another line, the graph holds
        no node at a path, or another node already holds the id a node takes once renamed."""
        if any(len(name.splitlines()) > 1 for name in names.values()):
            return None
        held = {path: self._held(path) for path in names}
        if not all(held.values()) or any(self._names.taken(node, names[path]) for path, nodes in held.items() for node in nodes):
            return None
        return held

    def fact_given(self, node: Node, fact: str, value: FactValue) -> None:
        """Give node value as fact: on the parsed part it is, or among its facts for a node a saved graph made."""
        if fact in node.graph_facts:
            setattr(node, fact, value)
        else:
            node.set_fact(fact, value)
        node.forget_rules()

    def links_given(self, node: Node, relation: str, targets: list[Node], back: str = "") -> None:
        """Have node lead to targets by relation, in their order and each once, in place of the nodes it led to, with
        back, the relation each target records node by, when there is one: an edge to a node it led to already keeps
        what the edge said, and only the nodes it leads to no more record it no more. Only the edges of node and of
        those nodes are read, however many the graph holds."""
        edges, index = self._nodes.graph.edges, self._nodes.edge_index
        held = {id(edge.child): edge for edge in index.from_parent(relation, node)}
        given = {id(target): target for target in targets}
        if list(held) == list(given):
            return
        index.drop_edges(list(held.values()))
        for key, target in given.items():
            edges.relate(relation, node, target, held[key].facts if key in held else None)
        if not back:
            return
        for edge in (held[key] for key in held if key not in given):
            theirs = self._nodes.graph.practices.part_of(edge.child.practice).edge_index
            theirs.drop_edges([each for each in theirs.from_parent(back, edge.child) if each.child is node])
        for target in (given[key] for key in given if key not in held):
            edges.relate(back, target, node)

    def _place_among_held(self, node: Node) -> None:
        """Put node among the nodes its file's File node holds just before the first one written below it, and keep the
        file's heading sections as the file now reads, as a read of the file would."""
        held = self._nodes.file_node(self._file)
        if held is None:
            return
        below = [edge.child for edge in self._nodes.edge_index.from_parent(_FILE_HOLDS, held) if edge.child is not node and edge.child.source is not None and edge.child.source.start_line > node.source.start_line]
        if below:
            self._nodes.edge_index.move_before(_FILE_HOLDS, node, min(below, key=lambda each: each.source.start_line))
        self._read_sections_of(self._file)

    def _holders_end_on(self, node: Node, parent: Node) -> None:
        """End parent, and each node above it read from this file, no earlier than node, the node it now holds, and as
        far past it as it ended past what it held before: a read of the file ends a node holding others on its last
        one's lines at the earliest, and on the lines after them it ended on, such as the blank line that closes a
        bounded context before the next one's heading; lines put in just after a node's last move no end."""
        held_before, end = self._last_held_end(parent, node), node.source.end_line
        holder: Node | None = parent
        while holder is not None and holder.source is not None and holder.source.file == self._file:
            ended = holder.source.end_line
            if ended and ended < end:
                holder.source.end_line = end + max(0, ended - held_before) if held_before else end
            held_before, end = ended, max(holder.source.end_line or 0, end)
            holder = self._nodes.edge_index.direct_parent(holder)

    def _last_held_end(self, parent: Node, node: Node) -> int:
        """The last line any child of parent other than node, read from this file, ends on; none when it holds no
        other."""
        children = self._nodes.edge_index.direct_children(parent)
        return max((child.source.end_line or 0 for child in children if child is not node and child.source is not None and child.source.file == self._file), default=0)

    def _place_among_siblings(self, node: Node, parent: Node) -> None:
        """Put node among parent's children it hangs with, by the edge that hangs it there, just before the first one
        this file writes below it, as a read of the file orders them."""
        index = self._nodes.edge_index
        edge = index.direct_edge(node)
        if edge is None or edge.parent is not parent:
            return
        below = [each.child for each in index.from_parent(edge.kind, parent) if each.child is not node and each.child.source is not None and each.child.source.file == self._file and each.child.source.start_line > node.source.start_line]
        if below:
            index.move_before(edge.kind, node, min(below, key=lambda each: each.source.start_line))

    def _tree_placed_again(self) -> None:
        """Have the practice's explorer tree placed again from its edges before it is next read (``rebuild_trees``),
        not while the edit is answered: the edit's answer reads no tree, and placing every node of a map the size of
        this repository's took a seventh of a second."""
        self._nodes.graph.practices.rebuild_trees([self._nodes.root.practice])

    def _read_sections_of(self, file: str) -> None:
        """Keep the heading sections of the File node of file as the file now reads, as a read of the file would."""
        held = self._nodes.file_node(file)
        if held is not None and held.has_fact(_SECTIONS_FACT):
            text = text_at(Path(self._nodes.source_root) / file)
            held.data[_SECTIONS_FACT] = [list(section) for section in MarkdownText(text).sections()]

    def _read_here_under(self, node: Node) -> list[Node]:
        """node and every node under it that the graph read from this file, under the kinds of edge its practice holds
        its parts by (``under_kinds``), else under every direct edge and every edge to a part no direct edge places,
        such as a class's property its group holds or an operation's parameter (``_parts_of``). Each node once: a part
        that leads back to itself, as an operation no direct edge places that calls itself does, was walked again each
        time it came round, and a dev lane's replay stood in this walk for over ten minutes, its memory growing and every
        other graph call waiting behind it (card 0addf4996dae)."""
        found, pending, seen = [], [node], set()
        index = self._nodes.edge_index
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            found.append(each)
            if self.under_kinds:
                edges = [edge for kind in self.under_kinds for edge in index.from_parent(kind, each) if edge.display == "direct"]
            else:
                edges = self._parts_of(each)
            pending.extend(edge.child for edge in edges if edge.child.source is not None and edge.child.source.file == self._file and self._held_only_by(edge.child, edge.kind, each))
        return found

    def _parts_of(self, node: Node) -> list[Edge]:
        """The edges node holds its parts by: each direct edge it hangs a child under, and each edge to a child no
        direct edge places that is written within node's own lines, such as a class's property its group holds or an
        operation's parameter."""
        index = self._nodes.edge_index
        direct = [edge for edge in (index.direct_edge(child) for child in index.direct_children(node)) if edge is not None]
        return direct + [edge for edge in index.leaving(node) if edge.display != "direct" and index.direct_parent(edge.child) is None and _written_within(edge.child, node)]

    def _held_only_by(self, child: Node, kind: str, parent: Node) -> bool:
        """Whether parent is the only node holding child by kind, as an example two scenarios share is not; a kind of
        edge no two parents share holds it alone."""
        return kind not in self.shared_kinds or all(edge.parent is parent for edge in self._nodes.edge_index.of(kind) if edge.child is child)

    def _read_here(self, path: str) -> Node | None:
        """The node at path (``_held``), when the graph read it from this file."""
        return next((node for node in self._held(path) if node.source is not None and node.source.file == self._file), None)

    def _held(self, path: str) -> list[Node]:
        """The nodes at path (``Node.path``), the path an edit read its part at: one for each file it is written in."""
        return self._nodes.nodes_at_path(path)

    def _count_children_of(self, parent: Node) -> None:
        """Count parent's children again, by the kind of edge its practice counts them by (``children_counted_by``),
        when parent keeps a count of them."""
        if self.children_counted_by and parent.has_fact(_CHILD_COUNT_FACT):
            parent.data[_CHILD_COUNT_FACT] = len(self._nodes.edge_index.from_parent(self.children_counted_by, parent))
