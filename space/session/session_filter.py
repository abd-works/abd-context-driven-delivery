"""SessionFilter - what a session narrows its checkout's one knowledge graph to (CDR 0007 of harness/graph): three
areas, each the node paths of every practice the work touches, kept in its session.json and edited as the work goes on."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Iterable

from harness.graph.file_node import FILE_NODE_TYPE
from harness.installation.data_class import data_fields
from space.session.session_record import SessionFields

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from space.session.session import Session

# The three areas, in the person's words (2026-12-14): the primary area of change is the new code, or the packages,
# stories and epics the work changes; the areas impacted use it, so they may change a little and are tested again; the
# areas depended on are what its code uses.
PRIMARY_AREA_OF_CHANGE = "primary_area_of_change"
AREAS_IMPACTED = "areas_impacted"
AREAS_DEPENDED_ON = "areas_depended_on"
AREAS = (PRIMARY_AREA_OF_CHANGE, AREAS_IMPACTED, AREAS_DEPENDED_ON)

# An area as session.json keeps it: each practice's key with the node paths of that practice it holds, in order.
Area = dict[str, list[str]]

# How many nodes a search for one to put in an area answers: more than a person reads through says to write more of it.
_MOST_MATCHING = 20


class UnknownAreaError(ValueError):
    """An area was named that is none of the three a session filters by."""

    def __init__(self, area: str) -> None:
        super().__init__(f"{area} is no area of a session; the areas are {', '.join(AREAS)}")
        self.area = area


class NotANodePathError(ValueError):
    """A path was put in an area that no node of the practice is at, such as a story's name for its path: an area holds
    each node by its path, so a rename keeps it and a name never matches two nodes by chance."""

    def __init__(self, practice: str, paths: list[str]) -> None:
        super().__init__(
            f"no node of {practice} is at {', '.join(paths)}: put each node in an area by its path, as the explorer's row"
            " ends with it (id:<path>), never by its name"
        )
        self.practice = practice
        self.paths = paths


class MisshapenFilterError(ValueError):
    """The filter session.json holds is not three areas each holding a list of node paths for each practice, so it is
    refused by name, never read as no filter, which would widen the session to the whole repository unseen."""

    def __init__(self, found: object) -> None:
        super().__init__(f"session.json's filter must hold, for each area, a list of node paths for each practice: found {found!r}")
        self.found = found


@data_fields
@dataclass(frozen=True)
class AreaNode:
    """A node one of a session's areas holds, or one found to put in an area, as a person reads it: the practice it is of,
    its path, its name and its kind, such as Story. Its name and kind are empty when no node of the graph is at the path
    now, such as a story renamed or removed since."""

    practice: str
    path: str
    name: str
    kind: str


class GraphNodePaths:
    """The session's knowledge graph asked whether a path is a node's, and which nodes link to an area and which it
    links to: the one place the filter reads the graph."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def reach(self, primary: Area) -> tuple[Area, Area]:
        """The nodes outside primary, by practice, whose links reach a node of primary or one under it (the areas
        impacted), and those its nodes' links reach (the areas depended on). A link is any edge that does not hang a
        node under its parent in the tree, such as a call, a step's invoked operation or a story's realizing class; the
        tree's own edges only say what is under what."""
        practices = list(self._session.graph.practices.opened.values())
        inside = self._inside(practices, primary)
        linking, linked = _Reached(inside), _Reached(inside)
        for node in inside.values():
            for index in (practice.reading.in_graph.edge_index for practice in practices):
                linking.add(edge.parent for edge in index.reaching(node) if edge.display not in _TREE_DISPLAYS)
                linked.add(edge.child for edge in index.leaving(node) if edge.display not in _TREE_DISPLAYS)
        return linking.area, linked.area

    def _inside(self, practices: list, primary: Area) -> dict[int, Node]:
        """Each node of primary, and every node the tree hangs under one, by its identity."""
        held = {practice.key: practice for practice in practices}
        pending = [node for key, paths in primary.items() if key in held for path in paths for node in self._nodes_at(key, path)]
        inside: dict[int, Node] = {}
        while pending:
            node = pending.pop()
            if id(node) in inside:
                continue
            inside[id(node)] = node
            pending.extend(node.practice.reading.in_graph.edge_index.direct_children(node))
        return inside

    def missing(self, practice: str, paths: list[str]) -> list[str]:
        """Each of paths no node of the practice whose key is practice is at; a practice the graph does not hold is
        refused (*UnknownPractice*)."""
        return [path for path in paths if not self._nodes_at(practice, path)]

    def nodes_of(self, area: Area) -> list[AreaNode]:
        """The node at each path area holds, by practice, in its order."""
        return [self._node_at(practice, path) for practice, paths in area.items() for path in paths]

    def _node_at(self, practice: str, path: str) -> AreaNode:
        held = self._nodes_at(practice, path) if practice in self._session.graph.practices.opened else []
        return AreaNode(practice, path, held[0].name, held[0].type_label) if held else AreaNode(practice, path, "", "")

    def _nodes_at(self, practice: str, path: str) -> list[Node]:
        """The nodes of the opened practice keyed practice at path, its files and those above it read first: a session's
        graph opens by names, epics down to stories, and holds a scenario or a class only once the file behind it is
        read (``GraphReads.open_path``, card ff6d88a35590)."""
        practices = self._session.graph.practices
        practices.named(practice)
        self._session.graph.reads.open_path(practice, path)
        return practices.named(practice).reading.in_graph.nodes_at_path(path)

    def matching(self, text: str) -> list[AreaNode]:
        """The first nodes a person means by text, whatever its letters' case: the node at that path, else each node whose
        name holds it, the node of that very name first, then those whose name starts with it, and of those alike the one
        highest in its tree, so an epic comes before its steps. A file is no node of the model, so none is answered."""
        wanted = text.strip().casefold()
        if not wanted:
            return []
        found = {
            (practice, node.path): AreaNode(practice, node.path, node.name, node.type_label)
            for practice, opened in self._session.graph.practices.opened.items()
            for node in self._meant_by(wanted, opened.reading.in_graph)
        }
        return sorted(found.values(), key=lambda node: self._place_of(node, wanted))[:_MOST_MATCHING]

    def _meant_by(self, wanted: str, in_graph: PracticeNodes) -> list[Node]:
        """The nodes of one practice at the path wanted, else those of the model whose name holds it."""
        return in_graph.nodes_at_path(wanted) or [
            node for node in in_graph.nodes()
            if wanted in node.name.casefold() and node.type != FILE_NODE_TYPE and not node.is_group and node.path
        ]

    def _place_of(self, node: AreaNode, wanted: str) -> tuple[bool, bool, bool, int, str]:
        name = node.name.casefold()
        return node.path != wanted, name != wanted, not name.startswith(wanted), node.path.count("/"), node.path


# The edge displays that hang a node under its parent in the tree, which say what is under what, never what uses what.
_TREE_DISPLAYS = frozenset({"direct", "gathered"})


class _Reached:
    """The nodes a walk of links reached outside the nodes it started inside, kept as an area: their paths by practice,
    each once, in the order reached. A node the tree holds one of those nodes under, such as the package a class sits
    in, is not reached by being its container; a file, such as the story map's, is no node of the model, so it is not
    reached either; and a node under another reached node is said by that node alone, so a class stands for the
    operations it holds."""

    def __init__(self, inside: dict[int, Node]) -> None:
        self._inside = inside
        self._above_inside = {id(above) for node in inside.values() for above in _tree_ancestors(node)}
        self._reached: dict[int, Node] = {}

    def add(self, nodes: Iterable[Node]) -> None:
        for node in nodes:
            if id(node) in self._inside or id(node) in self._above_inside or node.practice is None or node.type == FILE_NODE_TYPE:
                continue
            self._reached.setdefault(id(node), node)

    @property
    def area(self) -> Area:
        area: Area = {}
        for node in self._reached.values():
            if any(id(above) in self._reached for above in _tree_ancestors(node)):
                continue
            paths = area.setdefault(node.practice.key, [])
            if node.path not in paths:
                paths.append(node.path)
        return area


def _tree_ancestors(node: Node) -> list[Node]:
    """The nodes the tree holds node under, nearest first."""
    ancestors, parent = [], node.practice.reading.in_graph.edge_index.direct_parent(node) if node.practice is not None else None
    while parent is not None and all(parent is not each for each in ancestors):
        ancestors.append(parent)
        parent = parent.practice.reading.in_graph.edge_index.direct_parent(parent) if parent.practice is not None else None
    return ancestors


class SessionFilter:
    """The three areas one session narrows its checkout's graph to, each holding, for each practice the work touches,
    the paths of its nodes: code packages and modules, epics, sub-epics, stories, scenarios and model nodes alike. The
    areas narrow what the agent sees; the graph itself stays whole, so its rules and links still run on every node. A
    path put in an area must be a node's of the graph now; one taken out need not be, since the node may have been
    renamed or removed since."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._node_paths = GraphNodePaths(session)

    @property
    def areas(self) -> dict[str, Area]:
        """Every area, primary area of change first, each with its node paths by practice; an area nothing was put in
        holds none."""
        kept = self._kept(self._session.record.fields)
        return {area: kept.get(area, {}) for area in AREAS}

    @property
    def shown_areas(self) -> Area:
        """The node paths, by practice, of every area together, each once, in the order the areas come: what the
        session's views of its graph show (``GraphPractices.narrowed_by``); none while no area holds any, so its views
        show the whole graph."""
        shown: Area = {}
        for paths_by_practice in self.areas.values():
            for practice, paths in paths_by_practice.items():
                shown[practice] = list(dict.fromkeys([*shown.get(practice, []), *paths]))
        return shown

    @property
    def nodes(self) -> dict[str, list[AreaNode]]:
        """Every area, primary area of change first, each with its nodes as a person reads them."""
        return {area: self._node_paths.nodes_of(held) for area, held in self.areas.items()}

    def of(self, area: str) -> Area:
        """The node paths, by practice, area holds."""
        return self.areas[self._known(area)]

    def set(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Make paths the nodes of practice that area holds, in place of those it held, and answer every area."""
        return self._changed(self._known(area), practice, self._checked(practice, paths), lambda held, given: given, "set")

    def add(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Add paths to the nodes of practice that area holds, each once, after those it holds, and answer every area."""
        return self._changed(self._known(area), practice, self._checked(practice, paths), lambda held, given: held + [path for path in given if path not in held], "add")

    def work_out(self, primary_area_of_change: Area) -> dict[str, Area]:
        """Set the primary area of change to the node paths given, by practice, and work the other two areas out from the
        graph's links in place of what they held: the areas impacted, the nodes whose links reach it, and the areas
        depended on, the nodes its links reach. Answer every area, for the person to confirm or correct with set, add
        and remove. A path no node is at is refused, naming it, and nothing is kept."""
        primary = {practice: self._checked(practice, paths) for practice, paths in primary_area_of_change.items() if paths}
        impacted, depended_on = self._node_paths.reach(primary)
        worked_out = {PRIMARY_AREA_OF_CHANGE: primary, AREAS_IMPACTED: impacted, AREAS_DEPENDED_ON: depended_on}

        def kept(fields: SessionFields) -> None:
            fields.filter = {area: held for area, held in worked_out.items() if held}

        self._session.record.update(kept, f"filter worked out from {primary}")
        return self.areas

    def remove(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Take paths out of the nodes of practice that area holds, and answer every area."""
        return self._changed(self._known(area), practice, list(paths), lambda held, given: [path for path in held if path not in given], "remove")

    def matching(self, text: str) -> list[AreaNode]:
        """The nodes of the whole graph a person means by text, for one to be put in an area."""
        return self._node_paths.matching(text)

    def _changed(self, area: str, practice: str, paths: list[str], change: Callable[[list[str], list[str]], list[str]], said: str) -> dict[str, Area]:
        def kept(fields: SessionFields) -> None:
            areas = self._kept(fields)
            held = areas.get(area, {})
            now = change(list(dict.fromkeys(held.get(practice, []))), list(dict.fromkeys(paths)))
            areas[area] = {**held, practice: now} if now else {key: value for key, value in held.items() if key != practice}
            fields.filter = {name: by_practice for name, by_practice in areas.items() if by_practice}

        self._session.record.update(kept, f"filter {said} {area} {practice}: {', '.join(paths)}")
        return self.areas

    def _checked(self, practice: str, paths: list[str]) -> list[str]:
        missing = self._node_paths.missing(practice, list(paths))
        if missing:
            raise NotANodePathError(practice, missing)
        return list(paths)

    def _known(self, area: str) -> str:
        if area not in AREAS:
            raise UnknownAreaError(area)
        return area

    def _kept(self, fields: SessionFields) -> dict[str, Area]:
        held = fields.filter
        if not isinstance(held, dict) or not all(self._is_area(area) for area in held.values()):
            raise MisshapenFilterError(held)
        return {area: {practice: list(paths) for practice, paths in held_area.items()} for area, held_area in held.items()}

    def _is_area(self, area: object) -> bool:
        return isinstance(area, dict) and all(isinstance(paths, list) and all(isinstance(path, str) for path in paths) for paths in area.values())
