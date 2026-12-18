"""SessionFilter - what a session narrows its checkout's one knowledge graph to (CDR 0007 of harness/graph): three
areas, each the node paths of every practice the work touches, kept in its session.json and edited as the work goes on."""

from __future__ import annotations

import os
import threading
import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from harness.graph.file_node import FILE_NODE_TYPE
from harness.installation.data_class import data_field, data_fields
from harness.process.whole_path import whole_path, whole_paths_kept
from space.session.area_files import AreaFiles
from space.session.opened_paths import OpenedPaths
from space.session.session_record import SessionFields

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.graph.practice_reading import PracticeReading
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


class AreaFileAdded:
    """What adding a file or folder to one of a session's areas did, as the Files app's file menu tells it: the nodes the file holds that were added, each once, those the area already held, and the sentence the page says, naming them by name, the first three and how many more, and the area as a person reads it. A file the knowledge graph reads nothing from adds nothing and says so."""

    # How many nodes the sentence names before it counts the rest.
    MOST_NAMED = 3

    def __init__(self, path: str, area: str, added: list[AreaNode], already_held: list[AreaNode]) -> None:
        self._path = path
        self._area = area
        self._added = added
        self._already_held = already_held

    @property
    @data_field
    def path(self) -> str:
        """The file or folder added, as the page named it."""
        return self._path

    @property
    @data_field
    def area(self) -> str:
        """The area it was added to: primary_area_of_change, areas_impacted or areas_depended_on."""
        return self._area

    @property
    @data_field
    def added(self) -> list[AreaNode]:
        """The nodes the file holds that the area now holds and did not before."""
        return list(self._added)

    @property
    @data_field
    def already_held(self) -> list[AreaNode]:
        """The nodes the file holds that the area held already, kept once."""
        return list(self._already_held)

    @property
    @data_field
    def said(self) -> str:
        """What the page tells the person: the nodes added and those already held, by name, or why nothing was added."""
        area = self._area.replace("_", " ").capitalize()
        if not self._added and not self._already_held:
            return f"{self._path} was not added to {area}: the knowledge graph reads nothing from it"
        if not self._added:
            return f"{self._named(self._already_held)} {self._is_or_are(self._already_held)} already in {area}"
        held = f"; {self._named(self._already_held)} {self._is_or_are(self._already_held)} already in it" if self._already_held else ""
        return f"{self._named(self._added)} added to {area}{held}"

    @classmethod
    def _named(cls, nodes: list[AreaNode]) -> str:
        """The nodes as a person reads them in a sentence, each name once: Order and Refund, or the first few and how
        many more."""
        names = list(dict.fromkeys(node.name for node in nodes))
        more = len(names) - cls.MOST_NAMED
        said = [*names[: cls.MOST_NAMED], f"{more} more"] if more > 0 else names
        return f"{', '.join(said[:-1])} and {said[-1]}" if len(said) > 1 else "".join(said)

    @staticmethod
    def _is_or_are(nodes: list[AreaNode]) -> str:
        return "are" if len({node.name for node in nodes}) > 1 else "is"


class GraphNodePaths:
    """The session's knowledge graph asked whether a path is a node's, and which nodes link to an area and which it
    links to: the one place the filter reads the graph."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._opened = OpenedPaths()
        self._working_out = threading.RLock()
        # The files answered last, with what they were worked out from (``files_of``).
        self._files: tuple[tuple, AreaFiles] | None = None

    def reach(self, primary: Area) -> tuple[Area, Area]:
        """The nodes outside primary, by practice, whose links reach a node of primary or one under it (the areas
        impacted), and those its nodes' links reach (the areas depended on). A link is any edge that does not hang a
        node under its parent in the tree, such as a call, a step's invoked operation or a story's realizing class; the
        tree's own edges only say what is under what."""
        practices = list(self._session.graph.practices.opened.values())
        self._open(primary)
        self._open_users(self._inside(practices, primary))
        inside = self._inside(practices, primary)
        linking, linked = _Reached(inside), _Reached(inside)
        for node in inside.values():
            for index in (practice.reading.in_graph.edge_index for practice in practices):
                linking.add(edge.parent for edge in index.reaching(node) if edge.display not in _TREE_DISPLAYS)
                linked.add(edge.child for edge in index.leaving(node) if edge.display not in _TREE_DISPLAYS)
        return linking.area, linked.area

    def _open_users(self, inside: dict[int, Node]) -> None:
        """Read each file whose text names a class of inside, all at once, since a graph opened by names holds no link of
        a file it has not read: without them the areas worked out told that nothing reaches the class."""
        classes = [node for node in inside.values() if node.type == "OoadClass"]
        self._session.graph.reads.open_files(list(dict.fromkeys(file for node in classes for file in node.practice.reading.files_unread_naming(node) or [])))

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
            pending.extend(node.practice.reading.in_graph.edge_index.placed_children(node))
        return inside

    def missing(self, practice: str, paths: list[str]) -> list[str]:
        """Each of paths no node of the practice whose key is practice is at; a practice the graph does not hold is
        refused (*UnknownPractice*)."""
        self._open({practice: paths})
        return [path for path in paths if not self._nodes_at(practice, path)]

    def nodes_of(self, area: Area) -> list[AreaNode]:
        """The node at each path area holds, by practice, in its order."""
        self._open(area)
        return [self._node_at(practice, path) for practice, paths in area.items() for path in paths]

    def files_of(self, area: Area) -> AreaFiles:
        """The files and folders the nodes of area, and every node under one, are written in. A practice the graph does not
        hold, such as one switched off since, and a path no node is at any more have none. Kept while area, the practices
        the graph holds, what the graph holds and the files on the disk stay as they are, since every list a page shows
        asks for them and the nodes of one session's areas are thousands. A file changed and not added or deleted leaves them
        as they are until the graph reads it. A second ask made meanwhile waits for the first and takes its answer, since a
        page asks for two lists at once as it opens."""
        with self._working_out:
            return self._files_worked_out(area)

    def _files_worked_out(self, area: Area) -> AreaFiles:
        graph, files = self._session.graph, self._session.session_files
        opened = graph.practices.opened
        held = {practice: paths for practice, paths in area.items() if practice in opened}
        root = Path(self._session.checkout.root)
        listed = files.files_at(root)
        # A graph opened by names holds a spec or a class only once it has listed the names every file gives.
        graph.reads.list_every_name()
        self._opened.open(graph, held, files.stamps_at(root))
        # The graph itself beside its count of changes: one made again counts from none.
        made_from = (weakref.ref(graph), graph.build.revision, held, listed)
        kept = self._files
        if kept is not None and kept[0] == made_from:
            return kept[1]
        with whole_paths_kept(files.whole_paths_at(root)):
            written = WrittenPlaces()
            for practice, paths in held.items():
                for node in (node for path in paths for node in opened[practice].reading.in_graph.nodes_at_path(path)):
                    written.add(node)
            from_top = self._session.repo.path_from_top
            found = AreaFiles(map(from_top, written.files), map(from_top, written.folders))
        self._files = (made_from, found)
        return found

    def _open(self, area: Area) -> None:
        """Read the files the nodes area holds are in, and those above them, all at once: read one node at a time, the
        541 of a session took over a minute. The names every file of a practice gives are held first, since a graph
        opened by names holds a spec or a class only once it has listed them, and a path it held no node at came with no
        name, as of a node renamed since, for a person to take out of the area (card 300fb6bcbc31)."""
        graph = self._session.graph
        graph.reads.list_every_name()
        graph.reads.open_files(list(dict.fromkeys(
            file for practice, paths in area.items() if practice in graph.practices.opened for path in paths for file in graph.reads.files_toward(practice, path))))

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

    def read_from(self, path: Path) -> list[AreaNode]:
        """The highest nodes the graph reads from the file at path, or from the files of the folder at path, each practice's
        in the files' order (*ReadFromPath*); none of a file no practice reads a node from. Each file a node of its
        practice does not already stand for is read first, since a graph opened by names holds a class or a scenario only
        once its file is read; a file the graph has read is not read again. The nodes are read while the graph's reads are
        held, so a read of every file under way on another thread, which gives way between its steps, never shows a node
        it has read and not yet placed under its parents, as a story named by its own name alone (card a0340078e944)."""
        graph = self._session.graph
        with graph.reads.taken():
            opened = graph.practices.opened
            read = [ReadFromPath(practice.reading, path) for practice in opened.values()]
            files = self._session.session_files.files_at(path)
            graph.reads.open_files([file for file in files if any(each.is_to_read(file) for each in read)])
            nodes = [AreaNode(key, node.path, node.name, node.type_label) for key, practice in opened.items() for node in ReadFromPath(practice.reading, path).highest]
        return list({(node.practice, node.path): node for node in nodes}.values())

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
            node for node in (*in_graph.nodes(), *in_graph.named_only())
            if wanted in node.name.casefold() and node.type != FILE_NODE_TYPE and not node.is_group and node.path
        ]

    def _place_of(self, node: AreaNode, wanted: str) -> tuple[bool, bool, bool, int, str]:
        name = node.name.casefold()
        return node.path != wanted, name != wanted, not name.startswith(wanted), node.path.count("/"), node.path


class WrittenPlaces:
    """The files and folders nodes are written in, each absolute, gathered one node at a time with everything under it. A
    node read from a folder as a whole, such as a package, is written in that folder, and in the model documents that
    describe it. An epic, a sub-epic or a story is written on its map, and its scenarios and tests in the folder named by
    its path (``story_tests/<epic>/<sub-epic>``), which is taken whole once a file of one of its stories is found there,
    so a file added later is in it too."""

    def __init__(self) -> None:
        self.files: set[Path] = set()
        self.folders: set[Path] = set()

    def add(self, node: Node) -> None:
        """Gather what node and every node the tree hangs under it are written in."""
        own = self._files_of(node)
        pending, seen = [node], set()
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            folder = self._folder_of(each)
            if folder is not None:
                self.folders.add(folder)
            files = self._files_of(each)
            self.files |= files
            self.folders.update(mirror for file in files - own if (mirror := self._mirror_of(node, file)) is not None)
            if folder is None:
                pending.extend(each.practice.reading.in_graph.edge_index.direct_children(each))

    def _files_of(self, node: Node) -> set[Path]:
        return {*node.written_files, *node.practice.reading.files_behind(node)}

    def _folder_of(self, node: Node) -> Path | None:
        """The folder node is read from as a whole, such as a package's; none for a node read from a file."""
        if node.source is None or not node.source.file:
            return None
        place = whole_path(Path(node.practice.reading.in_graph.source_root) / node.source.file)
        return place if place.is_dir() else None

    def _mirror_of(self, node: Node, file: Path) -> Path | None:
        """The nearest folder above file named by node's whole path; none when file sits in no such folder."""
        return next((folder for folder in file.parents if folder.as_posix().endswith(f"/{node.path}")), None)


class ReadFromPath:
    """What one practice reads from a file, or from the files of a folder: the nodes a person means by putting that file or
    folder in an area. A folder a node stands for, such as a package, is that node, whatever its files hold."""

    def __init__(self, reading: PracticeReading, path: Path) -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        # The practice names its files from its own source root.
        self._root = Path(self._in_graph.source_root_path).resolve()
        self._named = self._from_root(path)
        self._folders = self._folders_stood_for()

    def is_to_read(self, file: Path) -> bool:
        """Whether the practice may read nodes from file that no folder's node stands for."""
        return not self._is_stood_for(self._from_root(file)) and self._reading.may_read([file])

    @property
    def highest(self) -> list[Node]:
        """Each node written in the files with none above it in the tree written there too, so a class stands for its
        operations, and each node the files only head, such as a story in its scenarios file, while nothing under it is
        written there: a scenarios file holds its scenarios, not the story or sub-epic they belong to."""
        naming = [node for node in self._in_graph.naming_lines_where(self._is_asked_for) if node.type != FILE_NODE_TYPE and not node.is_group and node.path]
        headed = [node for node in naming if self._is_only_headed(node)]
        written = [node for node in naming if node not in headed]
        above = {id(node): self._above(node) for node in naming}
        held, above_any = {_place(node) for node in written}, set().union(*above.values())
        highest = [
            *(node for node in written if above[id(node)].isdisjoint(held)),
            *(node for node in headed if _place(node) not in above_any | held),
        ]
        return sorted(highest, key=lambda node: (node.source.file, node.source.start_line))

    def _above(self, node: Node) -> set[tuple[str, str]]:
        """The place of each node that node belongs to, up its tree: an operation's parameter and a class's property
        belong to it by an edge of their own, which the direct edges leave out (*EdgeIndex* ``belongs_to``)."""
        above: set[tuple[str, str]] = set()
        holding = self._in_graph.edge_index.belongs_to(node)
        while holding is not None and _place(holding) not in above:
            above.add(_place(holding))
            holding = holding.practice.reading.in_graph.edge_index.belongs_to(holding) if holding.practice is not None else None
        return above

    def _folders_stood_for(self) -> list[str]:
        """Each folder, the one named or one in it, a node is read from as a whole, such as a package's."""
        files = {node.source.file for node in self._in_graph.naming_lines_where(self._is_under) if node.source is not None and self._is_under(node.source.file)}
        return [file for file in files if (self._root / file).is_dir()]

    def _is_only_headed(self, node: Node) -> bool:
        """Whether the files only write a heading of node, which is read from another file."""
        return not self._is_under(node.source.file) and any(self._is_under(heading.file) for heading in self._reading.headings_of(node))

    def _is_asked_for(self, file: str) -> bool:
        return self._is_under(file) and not self._is_stood_for(file)

    def _is_stood_for(self, file: str) -> bool:
        return any(file.startswith(f"{folder}/") for folder in self._folders)

    def _is_under(self, file: str) -> bool:
        return file == self._named or file.startswith(f"{self._named}/") or (self._named == "." and not file.startswith(".."))

    def _from_root(self, path: Path) -> str:
        return Path(os.path.relpath(path, self._root)).as_posix()


def _place(node: Node) -> tuple[str, str]:
    """Which node a node is, whichever of its files read it: its type and its path, since a parameter's path is its name
    alone, which may be a package's too."""
    return node.type, node.path


# The edge displays that hang a node under its parent in the tree, which say what is under what, never what uses what.
_TREE_DISPLAYS = frozenset({"direct", "gathered"})


class _Reached:
    """The nodes a walk of links reached outside the nodes it started inside, kept as an area: their paths by practice,
    each once, in the order reached. A node the tree holds one of those nodes under, such as the package a class sits
    in, is not reached by being its container, nor a parameter of an operation it started inside; a file, such as the story map's, is no node of the model, so it is not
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
            if any(id(above) in self._inside for above in _tree_ancestors(node)):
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
    """The nodes the tree holds node under, nearest first, a property's class and a parameter's operation among them."""
    ancestors, parent = [], _tree_parent(node)
    while parent is not None and all(parent is not each for each in ancestors):
        ancestors.append(parent)
        parent = _tree_parent(parent)
    return ancestors


def _tree_parent(node: Node) -> Node | None:
    return node.practice.reading.in_graph.edge_index.belongs_to(node) if node.practice is not None else None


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
    def area_files(self) -> AreaFiles:
        """The files every area together holds, worked out from the graph on each ask, so ask once for many paths; every
        file, without asking the graph, while no area holds anything."""
        shown = self.shown_areas
        return self._node_paths.files_of(shown) if shown else AreaFiles.whole()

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

    def read_from(self, path: Path) -> list[AreaNode]:
        """The highest nodes the graph reads from the file or folder at path, for them to be put in an area."""
        return self._node_paths.read_from(path)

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
