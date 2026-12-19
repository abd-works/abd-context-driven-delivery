"""LinksToMoved. A rename or a move of a node changes its path, and the path of every node under it, so each link that
reaches one of them from a node the edit leaves where it is, in any practice, is led to the new path by its holder's own
``relink`` edit, in the same edit (the person, 2026-12-15: "every crud; move, rename etc needs to work like above",
"EVERY SCHEMA, DON'T BE SPECIFIC TO UX"): a BDD describe's link to the class it describes, a UX screen's domain term,
a UX screen's link to a story, a UX interaction's links to the steps of the When→Then pair it carries out. A link's
words that name the node and the levels above it are given each renamed level's new name. A node whose path is its
place among its siblings, as a step's ``step-2``, gives the siblings after it other paths when it is moved before one
or taken out, and the links to those are led on too (*LinksToRenumbered*). The links are found as a removal finds those
it takes out (*LinksReaching*)."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.links_reaching import LinksReaching, ReachingLink
from harness.graph.node_links import LEADING_LINKS_TO_MOVED, LinkText

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph, Node
    from harness.graph.persistent_node import PersistentNode


class MovedLink(NamedTuple):
    """One link a rename or a move leads on: the link reaching the node (*ReachingLink*), the link as its holder wrote it
    before the edit, the path of the node it led to then, and the names of that node and of those above it then, the
    node's first."""

    reaching: ReachingLink
    written: str
    path: str
    names: list[str]

    def led_on(self, holders: HoldersLoaded, now: str) -> None:
        """Have the holder lead the link to now, the path the edit gave its node, through its ``relink`` edit, its words
        naming each level the edit renamed by its new name (``LinkText.led_to``), when the edit changed the path and left
        the link as its holder wrote it: a link the edit wrote itself, such as a class's name in another class's
        declaration, and one the holder writes in words of its own that the graph joins (*JoinedLinks*), are no longer
        held by those words, and are left as they are, as is a holder the graph holds no more where it was. The holder
        is loaded only for a link it still holds, once for every link it holds (*HoldersLoaded*)."""
        if now == self.path:
            return
        standing = self.reaching.standing
        if standing is None:
            return
        led = LinkText(self.written).led_to(now, self.names, names_at(self.reaching.target, now))
        holder = self._left_behind(standing, now, led, lambda: holders.of(self.reaching))
        if holder is not None:
            holder.relink(relation=self.reaching.relation, old=self.written, new=led)

    def moved_with_holder(self, now_at: Callable[[str], str]) -> MovedLink:
        """The link as it stands once the edit moved its holder with the node it leads to: its holder found at the path
        the edit gave it (now_at)."""
        return self._replace(reaching=self.reaching._replace(path=now_at(self.reaching.path)))

    def _left_behind(self, standing: PersistentNode, now: str, led: str, loaded: Callable[[], PersistentNode]) -> PersistentNode | None:
        """Whether standing, the holder, still writes the link to the old path once the edit is made: as it held it, and
        not to now, or, for a link the graph joins from the words of its file (*JoinedLinks*), which the graph leads to
        now with its node, in the words its own lines write (``writes_link_to``). A link the edit wrote itself, such as
        a class's name in another class's declaration, is left behind by neither. Answers the holder loaded (loaded) when
        it is, else none."""
        links = standing.link_fields[self.reaching.relation]
        held = links.held_named(standing, self.written)
        if held:
            return loaded() if not all(links.path_of(standing, link) == now for link in held) else None
        if not links.held_named(standing, led):
            return None
        holder = loaded()
        return holder if holder.writes_link_to(self.reaching.relation, self.path) else None


class HoldersLoaded:
    """Each holder the links a rename or a move leads on are held by, loaded as its tools load it the first time one of
    its links is led on (``ReachingLink.holder_named_by_tools``), then taken as the graph holds it before each later one
    (``PersistentNode.again``): a load makes the holder's practice current and reads the files toward its path, and an
    epic rename loaded the Guidance page's screen again for each of its 79 links to the epic's stories, each load
    working out the files of its 260 links again, 11 s of the rename under cProfile (card c03d9fe96bb4). The holders
    stand where they were, since the edit moves no node outside what it renames or moves, and no file is read between
    two of its relinks that a load would read."""

    def __init__(self, call: ToolCall, graph: Graph) -> None:
        self._call = call
        self._graph = graph
        # Each holder loaded, by its kind and the file and path its tools name it by.
        self._loaded: dict[tuple[type, str, str], PersistentNode] = {}

    def of(self, reaching: ReachingLink) -> PersistentNode:
        """The holder of reaching, loaded once for all its links, as the graph holds it now."""
        key = (reaching.kind, reaching.file, reaching.path)
        held = self._loaded.get(key)
        if held is not None:
            return held.again()
        held = self._loaded[key] = reaching.holder_named_by_tools(self._call, self._graph)
        return held


class LinksToMoved(LinksReaching):
    """*LinksToMoved* are the links that reach node, which a node tool is about to rename or move, or a node under it,
    from nodes outside them, or from one of them, as an interaction of a screen renamed that leads back to the screen
    (``held``, read before the edit); ``led_on`` leads each to its node's new path once the edit is made."""

    holders_inside_reach = True

    @property
    def held(self) -> list[MovedLink]:
        """Each link to lead on, with the link its holder writes now and the names its node's path gives now."""
        return [MovedLink(each, each.written, each.target.path, names_at(each.target, each.target.path)) for each in self.reaching]

    def led_on(self, held: list[MovedLink], change: NodeChange) -> None:
        """Lead each link of held to its node's new path once change, the rename or the move, is made: an edit of its
        own in the change log written in every format, which may lead a link another tool of its holder puts in, as an
        interaction's screen sets its When→Then pair (``LEADING_LINKS_TO_MOVED``). Each holder is loaded just before its
        first edit, once for all its links, and taken as the graph holds it before each later one, as an earlier edit may
        have read its file again (*HoldersLoaded*). Whoever keeps links outside the practices' files is
        told the new paths too (*MovesTold*)."""
        call = CALLS_BEING_ANSWERED.current or ToolCall({}, Path(self._graph.scope.folder))
        now_at = self._paths_after(change)
        holders = HoldersLoaded(call, self._graph)
        with LEADING_LINKS_TO_MOVED.editing():
            for link in held:
                (link.moved_with_holder(now_at) if link.reaching.inside else link).led_on(holders, now_at(link.path))
        self._graph.moves_told.moved(self._practice, now_at)

    def told(self, change: NodeChange) -> None:
        """Tell whoever keeps links outside the practices' files the paths change, the rename or the move, gave
        (*MovesTold*), when no link the knowledge graph holds reaches what it moved."""
        self._graph.moves_told.moved(self._practice, self._paths_after(change))

    @property
    def _practice(self) -> str:
        """The key of the practice of the node moved, read from its kind, since a node of a model opened apart from the
        graph, as a story map's, stands on no practice of the graph (``GraphPractices.key_of``)."""
        return self._graph.practices.key_of(type(self._node).practice_class) or ""

    def _paths_after(self, change: NodeChange) -> Callable[[str], str]:
        """The path a node at a path is at once change is made: the path change gives the node it moved, the file it
        moved it to asked when it moved it to another (``PersistentNode.moved_to_file``), followed by the levels under
        it, as the change log follows them (``NodeChange.path_after``)."""
        moved = type(self._node).moved_to_file(change, self._graph, change.file)
        head = moved[1] if moved is not None else change.path_after(change.node_path)
        changed = change.node_path

        def after(path: str) -> str:
            if head is None or (path != changed and not path.startswith(f"{changed}/")):
                return path
            return head + path[len(changed):]

        return after


class LinksToRenumbered(LinksToMoved):
    """*LinksToRenumbered* are the links that reach the siblings whose paths a move before another sibling, or a
    removal, of a node whose path is its place among them changes, as a step's ``step-2`` (``path_names_it``), and the
    nodes under them: each sibling after the place the node left or took is at the path its new place gives, and the
    links to it are led there (``led_on``) as a rename's are. The node is moved before the sibling other, or, with none,
    taken out."""

    def __init__(self, node: PersistentNode, other: PersistentNode | None) -> None:
        super().__init__(node)
        held = self._held_node()
        before = [each.path for each in LinksReaching(other).starts()] if other is not None else []
        knows_place = held is not None and (other is None or bool(before))
        self._renumbered = self._places_given(held, before[0] if before else None) if knows_place else {}

    def starts(self) -> list[Node]:
        """Each sibling whose place the edit changes, as the knowledge graph holds it."""
        held = self._held_node()
        return [node for node in self._siblings(held) if node.path in self._renumbered] if held is not None else []

    def _places_given(self, held: Node, before: str | None) -> dict[str, str]:
        """The path each sibling of held whose place the edit changes is at once it is made, by the one it is at now:
        the siblings in their order, held taken out and, when before names a sibling, put in just before it, each given
        the path of the place it then stands at."""
        order = self._siblings(held)
        paths = [node.path for node in order]
        after = [node for node in order if node is not held]
        if before is not None:
            at = next((index for index, node in enumerate(after) if node.path == before), len(after))
            after.insert(at, held)
        return {node.path: paths[index] for index, node in enumerate(after) if node.path != paths[index]}

    def _siblings(self, held: Node) -> list[Node]:
        """held and the nodes its parent holds in its file at paths of the same shape, their places alone told apart
        (``step-1``, ``step-2``), in the order their places give."""
        in_graph = held.practice.reading.in_graph
        parent = in_graph.edge_index.direct_parent(held)
        if parent is None:
            return [held]
        file = held.source.file if held.source is not None else None
        shape = _shape(held.path)
        siblings = [child for child in in_graph.edge_index.direct_children(parent) if child.source is not None and child.source.file == file and _shape(child.path) == shape]
        return sorted(siblings, key=lambda node: _place_key(node.path))

    def _paths_after(self, change: NodeChange) -> Callable[[str], str]:
        """The path a node at a path is at once the edit is made: under a sibling the edit gave another place, that
        place's path followed by the levels under it."""
        renumbered = self._renumbered

        def after(path: str) -> str:
            above = max((old for old in renumbered if path == old or path.startswith(f"{old}/")), key=len, default="")
            return renumbered[above] + path[len(above):] if above else path

        return after


def _shape(path: str) -> list[str]:
    """The last level of path with its numbers left out, as ``step-`` for ``step-2``."""
    return [part for part in _place_key(path) if isinstance(part, str)]


def _place_key(path: str) -> list[int | str]:
    """The last level of path, its numbers read as numbers, so ``step-10`` comes after ``step-9``."""
    leaf = path.rpartition("/")[2]
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", leaf)]


def names_at(node: Node, path: str) -> list[str]:
    """The names of the nodes node's practice holds at path and at each level above it, the one at path first; a level
    the practice holds no node at has no name."""
    in_graph = node.practice.reading.in_graph
    levels = path.split("/")
    names = []
    for depth in range(len(levels), 0, -1):
        held = in_graph.nodes_at_path("/".join(levels[:depth]))
        names.append(held[0].name if held else "")
    return names
