"""A story map changed outside the knowledge graph, as by hand or by another tool, read again in place: the map file
read by itself and each node the graph read from it changed only where the file now says something else, so an edit
that finds its map changed outside reads no other file and keeps every node of every other practice."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.file_lines import BuildReads

from cdd_guidance.practices.stories.model.moved_in_graph import FileAsItReads, MovedInGraph, NodeNames
from cdd_guidance.practices.stories.model.moved_story_files import MovedStoryFiles
from cdd_guidance.practices.stories.model.story_map import ACTORS_FACT, ESTIMATE_FACT, STORY_KIND_FACT, Epic, Increment, Story

if TYPE_CHECKING:
    from pathlib import Path

    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# The node types a story map writes, each heading one epic, sub-epic or story.
_MAP_TYPES = ("Epic", "SubEpic", "Story")
# The edges that order a node among its siblings: under its epic, and under the file it is read from.
_ORDERED_KINDS = ("decomposedInto", "holds")
_DESCRIPTION_FACT = "description_text"


class MapReadInPlace:
    """*MapReadInPlace* is the story map file one Stories practice read, read again by itself once it changed outside
    the graph, and taken on the nodes the graph read from it: each epic, sub-epic and story it still writes keeps its
    node, its lines, description, estimate, actors and kind as the file now holds them, and its place among its
    siblings; one the file calls by a new name in the same place is called by it; one the file writes under another
    parent by the same name is moved there with every node under it, as a move made in the Story UI moves it, and the
    story files of what moved are named to be read again by themselves (``story_files``); one the file no longer writes
    goes with every node under it; one it writes anew is recorded. It takes nothing when the change needs the story
    files read with the map: the map writes anything but epics and stories, a node that goes or is renamed holds a node
    read from another file, a node added is written in another file too, a node is moved under an epic the file writes
    anew, or a story is moved away from the folders its scenarios file sits in (*MovedStoryFiles*)."""

    def __init__(self, nodes: PracticeNodes, file: str) -> None:
        self._nodes = nodes
        self._file = file
        self._as_read = FileAsItReads(nodes, file)
        self._moved = MovedInGraph(nodes, file)
        self._names = NodeNames(nodes)
        # The story files of the nodes moved, to be read again once the map is taken; none until it is.
        self.story_files: list[Path] = []
        # Why the file was not taken on the graph's nodes, said to the person; empty until a read refuses it.
        self.refusal = ""

    def taken(self, practice: PracticeGuidance) -> bool:
        """Take the file as it now reads on the graph's nodes; whether the graph took it, and so holds what a read of the
        map with its story files would. When it did not, the graph is as it was, unless an addition the file writes
        could not be recorded, which only a read of the map with its story files puts right."""
        read = self._as_read.story_map()
        written = self._written(read)
        held = self._held()
        if written is None:
            return self._refused("it writes a part other than an epic, sub-epic, story or increment, or two parts at one path")
        if held is None:
            return self._refused("the knowledge graph holds two of its nodes at one path")
        found = self._renamed(held, written)
        if found is None:
            return self._refused("two nodes written anew could each be the one moved")
        renamed, moved = found
        now_at = {**{path: path for path in held if path in written}, **{path: anew for path, (anew, _) in {**renamed, **moved}.items()}}
        gone = [path for path in held if path not in now_at]
        added = [path for path in written if path not in set(now_at.values())]
        files = MovedStoryFiles(self._nodes, self._file, [(held[path], anew, part) for path, (anew, part) in moved.items()])
        if not self._may_change(held, written, gone, added, renamed):
            return self._refused("a node it takes out or renames holds a node read from another file, such as a scenario, or a node it adds is written in another file too")
        if not self._may_move(written, moved, added) or not files.may_move():
            return self._refused("a node moves under an epic it writes anew, or a story moves away from the folder its scenarios file sits in")
        for path in sorted(gone, key=lambda each: self._depth(held[each])):
            if self._moved_read_here(path):
                self._moved.removed(path)
        for path, (_, part) in renamed.items():
            self._names.call(held[path], part.name)
            held[path].forget_paths()
        placed = {anew: held[path] for path, anew in now_at.items()}
        for path, (anew, part) in moved.items():
            self._move(held[path], part, placed)
        with BuildReads():
            for path, anew in now_at.items():
                self._take(held[path], written[anew])
        for path in added:
            if any(path.startswith(f"{above}/") for above in added):
                # Recorded with the epic added above it, which records every node under it.
                continue
            parent = written[path].parent
            if not self._moved.added(path, self._as_read.path_of(parent) if isinstance(parent, Epic) else None, practice):
                return self._refused(f"the node it adds at {path} could not be recorded")
        self._moved.kept_as_read(self._ordered(read))
        files.drop_gone()
        self.story_files = files.to_read()
        return True

    def _refused(self, refusal: str) -> bool:
        """Keep why the file was not taken, and answer that it was not."""
        self.refusal = refusal
        return False

    def _written(self, read: StoryMap) -> dict[str, StoryNode] | None:
        """Each epic, sub-epic and story the file writes, by the path the graph holds it at; none when it writes any
        other part, such as a scenario, or two parts at one path."""
        written: dict[str, StoryNode] = {}
        for part in read.written_parts:
            if isinstance(part, Increment):
                continue
            if not isinstance(part, (Epic, Story)):
                return None
            path = self._as_read.path_of(part)
            if path in written:
                return None
            written[path] = part
        return written

    def _held(self) -> dict[str, Node] | None:
        """Each epic, sub-epic and story node the graph read from the file, by its path; none when two share one."""
        held: dict[str, Node] = {}
        for node in self._map_nodes():
            if node.path in held:
                return None
            held[node.path] = node
        return held

    def _map_nodes(self) -> list[Node]:
        return [node for kind in _MAP_TYPES for node in self._nodes.nodes(kind) if node.source is not None and node.source.file == self._file]

    def _renamed(self, held: dict[str, Node], written: dict[str, StoryNode]) -> tuple[dict[str, tuple[str, StoryNode]], dict[str, tuple[str, StoryNode]]] | None:
        """Each node the file now calls by a new name, and each it now writes under another parent, by its path, with
        the path and part the file writes it as. Renamed: a node the file no longer writes, under the parent it was
        under (by that parent's new path when it was renamed or moved too), whose siblings of its kind the file writes
        all but one of, and one written anew there, the only one of its kind. Moved: a node the file no longer writes,
        and the one node of its kind and name written anew under another parent. None when two nodes written anew
        could be the one moved."""
        gone = sorted((path for path in held if path not in written), key=lambda each: self._depth(held[each]))
        new = [path for path in written if path not in held]
        moved_to: dict[str | None, str | None] = {}
        renamed: dict[str, tuple[str, StoryNode]] = {}
        for path in gone:
            node = held[path]
            parent = self._nodes.edge_index.direct_parent(node)
            above = None if parent is None or parent is self._nodes.root else parent.path
            above = moved_to.get(above, above)
            under = [each for each in new if self._parent_path(written[each]) == above and self._same_kind(node, written[each]) and each not in {taken for taken, _ in renamed.values()}]
            same_name = [each for each in under if written[each].name == node.name]
            if same_name or (len(under) == 1 and len([each for each in gone if self._sibling(held, each, node, above, moved_to)]) == 1):
                found = (same_name or under)[0]
                renamed[path] = (found, written[found])
                moved_to[path] = found
        moved: dict[str, tuple[str, StoryNode]] = {}
        for path in gone:
            if path in renamed:
                continue
            taken = {each for each, _ in [*renamed.values(), *moved.values()]}
            same = [each for each in new if each not in taken and written[each].name == held[path].name and self._same_kind(held[path], written[each])]
            if len(same) > 1:
                return None
            if same:
                moved[path] = (same[0], written[same[0]])
        return renamed, moved

    def _may_move(self, written: dict[str, StoryNode], moved: dict[str, tuple[str, StoryNode]], added: list[str]) -> bool:
        """Whether each node moved goes under a parent the graph holds already, rather than one the file writes anew,
        whose recording would record the node moved under it a second time."""
        return not any(self._parent_path(part) in added for _, part in moved.values())

    def _move(self, node: Node, part: StoryNode, placed: dict[str, Node]) -> None:
        """Put node, which the file now writes as part under another parent, under that parent's node (placed holds each
        node kept by the path the file now writes it at), called by the id it is recorded under there, since an epic
        under another is a SubEpic; the nodes under it go with it."""
        above = self._parent_path(part)
        parent = self._nodes.root if above is None else placed[above]
        self._nodes.edge_index.drop(lambda edge: edge.kind == _ORDERED_KINDS[0] and edge.child is node)
        self._nodes.graph.edges.link(_ORDERED_KINDS[0], parent, node)
        if isinstance(part, Epic) and part.recorded_id != node.node_id and self._nodes.node(part.recorded_id) in (None, node):
            self._nodes.release(node)
            node.node_id, node.type = part.recorded_id, part.recorded_type
            self._nodes.hold(node)
        node.forget_paths()

    def _sibling(self, held: dict[str, Node], path: str, node: Node, above: str | None, moved_to: dict) -> bool:
        """Whether the node at path the file no longer writes sits under the parent above, of node's kind."""
        parent = self._nodes.edge_index.direct_parent(held[path])
        under = None if parent is None or parent is self._nodes.root else parent.path
        return moved_to.get(under, under) == above and (held[path].type == "Story") == (node.type == "Story")

    def _parent_path(self, part: StoryNode) -> str | None:
        return self._as_read.path_of(part.parent) if isinstance(part.parent, Epic) else None

    def _same_kind(self, node: Node, part: StoryNode) -> bool:
        return (node.type == "Story") == isinstance(part, Story)

    def _may_change(self, held: dict[str, Node], written: dict[str, StoryNode], gone: list[str], added: list[str], renamed: dict) -> bool:
        """Whether the nodes that go or are renamed hold only nodes read from this file, and no node added is written
        in another file too, such as a story a story test holds."""
        if any(not self._only_here(held[path]) for path in [*gone, *renamed]):
            return False
        names = {node.name for node in self._nodes.nodes("Story") if node.source is None or node.source.file != self._file}
        return not any(self._nodes.nodes_at_path(path) or (isinstance(written[path], Story) and written[path].name in names) for path in added)

    def _only_here(self, node: Node) -> bool:
        """Whether node, every node at its path and every node under it were read from this file."""
        if any(each is not node for each in self._nodes.nodes_at_path(node.path)):
            return False
        pending, seen = [node], set()
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            if each.source is None or each.source.file != self._file:
                return False
            pending.extend(self._nodes.graph.edges.direct_children(each))
        return True

    def _moved_read_here(self, path: str) -> bool:
        return any(node.source is not None and node.source.file == self._file for node in self._nodes.nodes_at_path(path))

    def _depth(self, node: Node) -> int:
        depth, above = 0, self._nodes.edge_index.direct_parent(node)
        while above is not None:
            depth, above = depth + 1, self._nodes.edge_index.direct_parent(above)
        return depth

    def _take(self, node: Node, part: StoryNode) -> None:
        """Give node the lines and facts part, the file as it now reads, writes for it."""
        node.source.start_line = part.source.start_line
        node.source.end_line = part.source.end_line or part.source.start_line
        if node.type == "Story":
            # A story runs to the end of the section its heading opens, its description included, as a read records it.
            node.source.widen_to_call_close()
        self._given(node, _DESCRIPTION_FACT, part.description_text)
        if isinstance(part, Epic) and (part.estimate or node.has_fact(ESTIMATE_FACT)):
            node.set_fact(ESTIMATE_FACT, part.estimate)
        if isinstance(part, Story):
            node.set_fact(ACTORS_FACT, list(part.actors))
            node.set_fact(STORY_KIND_FACT, part.kind)
        node.forget_rules()

    def _given(self, node: Node, fact: str, value: str) -> None:
        """Give node value as fact: on the parsed part it is, or among its facts for a node a saved graph made."""
        if fact in node.graph_facts:
            setattr(node, fact, value)
        else:
            node.set_fact(fact, value)

    def _ordered(self, read: StoryMap) -> list[Node]:
        """Put the nodes under each parent in the order the file writes them, and answer the parents."""
        parents: list[Node] = []
        pending: list[tuple[Node, list[StoryNode]]] = [(self._nodes.root, list(read.epics))]
        while pending:
            parent, parts = pending.pop(0)
            pairs = [(node, part) for node, part in ((self._held_at(part), part) for part in parts) if node is not None]
            nodes = [node for node, _ in pairs]
            for kind in _ORDERED_KINDS:
                for at in range(len(nodes) - 2, -1, -1):
                    self._nodes.edge_index.move_before(kind, nodes[at], nodes[at + 1])
            parents.append(parent)
            pending.extend((node, [*part.epics, *part.stories]) for node, part in pairs if isinstance(part, Epic))
        return parents

    def _held_at(self, part: StoryNode) -> Node | None:
        path = self._as_read.path_of(part)
        return next((node for node in self._nodes.nodes_at_path(path) if node.source is not None and node.source.file == self._file), None)
