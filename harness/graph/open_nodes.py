"""OpenNodes - which nodes one page of a session shows open, kept beside the session's graph, never in its nodes or its
change log."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.annotations.name import Name
from harness.installation.data_class import data_field, data_fields

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog
    from harness.graph.graph import Node

# A page's name, as the page sends it: the Knowledge Graph, the File Explorer, the Story UI. Kept to letters, digits and
# dashes, since it names the file the page's open nodes are kept in.
PAGE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")

# What sets a group's own name apart in the path it is kept open at, such as ``/@story-map`` for the Story Map area of the
# stories root: no node's local name holds an @, so a group is never taken for a node, nor for the node it sits under.
GROUP_IN_PATH = "/@"

# What sets a root's file apart in the name of the page a root read by its file is shown on (``page_of_file``).
FILE_IN_PAGE = "--"

# The longest a page named for a file may be, ".json" left out, so the file it is kept in stays well inside a Windows
# path: the session's work folder, open-nodes, and this.
PAGE_OF_FILE_LONGEST = 80

# How many hexadecimal digits of the hash of a file's path end the name of its page (``page_of_file``): 64 bits, so two
# files of one project never share a page.
FILE_HASH_DIGITS = 16


def page_of_file(page: str, file: str, project: Path) -> str:
    """The page a root read by its file is shown on, as page is for the root the session opens: page, then the end of
    file's path from project's top in the letters, digits and dashes a page's name holds, for a person to read, then a
    hash of that path, such as ``story-ui-lanes--context-story-map-md-<16 digits>`` for the lanes of
    ``.context/story-map.md``. So a root read by its file keeps its open nodes apart from the session's own root's, two
    files never share a page, such as ``a_b.md`` and ``a-b.md``, or ``Foo.md`` and ``foo.md`` where the file system keeps
    them apart, and one file named from the top or by its whole path, with either slash, always gets the same one. The
    name stays within PAGE_OF_FILE_LONGEST, however deep the file lies. The hash only names the file the page is kept in;
    it joins no nodes."""
    named = _named_from_top(file, project)
    digest = hashlib.sha256(named.encode("utf-8")).hexdigest()[:FILE_HASH_DIGITS]
    room = PAGE_OF_FILE_LONGEST - len(page) - len(FILE_IN_PAGE) - len(digest) - 1
    readable = re.sub(r"[^a-z0-9]+", "-", named.lower()).strip("-")[-room:].strip("-") if room > 0 else ""
    return f"{page}{FILE_IN_PAGE}{readable}-{digest}" if readable else f"{page}{FILE_IN_PAGE}{digest}"


def _named_from_top(file: str, project: Path) -> str:
    """file as one path from project's top, with forward slashes and each name in the case the file system has it: a
    relative path read from project's top, an absolute one as it is; a file outside project keeps its whole path."""
    top = project.resolve()
    path = Path(file.replace("\\", "/"))
    whole = (path if path.is_absolute() else top / path).resolve()
    try:
        return whole.relative_to(top).as_posix()
    except ValueError:
        return whole.as_posix()


@data_fields
@dataclass(frozen=True)
class OpenNodesHeld:
    """A page's open nodes as the session keeps them, for the page it names, each by its practice and path (open_nodes), with the id of each
    node the graph holds at those places now (open_node_ids), and the same for the nodes it keeps closed (closed_nodes,
    closed_node_ids), which a page whose nodes show open until closed, as the Story UI's lanes do, draws folded. A page
    drawn on another page's trees, as the File Explorer is on the Knowledge Graph's, finds its own open nodes among them
    by these ids: a group the explorer tree makes, such as the Story Map area, is kept at a place no entry's path names,
    so a page looking by place never finds it (card 17d7688e8ff0)."""

    page: str
    open_nodes: list[OpenNode]
    open_node_ids: list[str]
    closed_nodes: list[OpenNode]
    closed_node_ids: list[str]
    open_entries: list[str]
    closed_entries: list[str]

    @classmethod
    def of(cls, kept: OpenNodes, node_id_at: Callable[[OpenNode], str | None]) -> OpenNodesHeld:
        """The open and closed nodes kept, each with the id node_id_at finds at its place now, leaving out each it finds
        none for: the session's graph for a page reading its trees, or a map already shown, which holds the ids of its
        own nodes, for the pages it is shown on (``StoryMap.shown_on``), so that read never waits for the graph."""
        found = lambda nodes: [node_id for node_id in (node_id_at(node) for node in nodes) if node_id]
        return cls(kept.page, kept.open_nodes, found(kept.open_nodes), kept.closed_nodes, found(kept.closed_nodes), kept.open_entries, kept.closed_entries)


class PageNameRefused(ValueError):
    """A page named with anything but lower-case letters, digits and dashes."""

    def __init__(self, page: str) -> None:
        super().__init__(f"a page is named with lower-case letters, digits and dashes, such as knowledge-graph, not {page!r}")
        self.page = page


@data_fields
@dataclass(frozen=True)
class OpenNode:
    """A node a page shows open, by its identity: its practice and its path in that practice, as the change log names
    the node an edit changed (*ChangedNode*)."""

    practice: str
    path: str

    @classmethod
    def of(cls, node: Node) -> OpenNode:
        """node as a page keeps it open: its practice and its path. A group the explorer tree makes names no level of a
        path, so it has no path of its own: an area of a practice's root, such as the Story Map, is at its root's path,
        and a group of a node's relationships, such as the examples demonstrating a class, at its kind's name alone.
        Each is kept at the place of the node it sits under with its own name as the graph names it (``GROUP_IN_PATH``),
        never its label, so an area open is never taken for its root, closing one never closes the other, and a rename
        or move of the node above it carries it along."""
        if node.is_group and node.parent is not None:
            return cls(node.practice.key, f"{cls.of(node.parent).path}{GROUP_IN_PATH}{Name(node.name).kebab}")
        return cls(node.practice.key, node.path)

    @property
    def group_under(self) -> tuple[str, str] | None:
        """For a group kept open (``of``), the path of the node it sits under and its own name, as it is kept; none for
        any other node."""
        under, mark, name = self.path.rpartition(GROUP_IN_PATH)
        return (under, name) if mark else None

    def after(self, change) -> OpenNode | None:
        """This node as change leaves it: under the path a rename or a move of it, or of a node above it, gives it; none
        once the change removed it or a node above it; as it was for a change of another practice's node."""
        if change.practice and change.practice != self.practice:
            return self
        path = change.path_after(self.path)
        return None if path is None else OpenNode(self.practice, path)


class OpenNodesUnreadable(ValueError):
    """A page's kept open nodes that no longer read as written: refused, naming the file, rather than read as none open
    and written over."""

    def __init__(self, file: Path, reason: str) -> None:
        super().__init__(f"the open nodes kept in {file} do not read: {reason}")
        self.file = file


class OpenNodes:
    """*OpenNodes* is the view state of one page of a session: the nodes it shows open and those it shows closed, by
    each node's practice and path; a node it keeps neither shows as its page draws it at first, so a page whose nodes
    show open until closed, as the Story UI's lanes do, keeps the ones folded. Each node is kept by its practice and
    path, the identity every format joins by, so a node opened in the Knowledge Graph is the same node opened in the
    File Explorer. A rename or move made since the page last asked is followed through the change log
    (``NodeChange.path_after``), never by matching names, so a node renamed stays open under its new path and one
    removed is let go with every node under it. Every app's tree reads and keeps its open nodes here, so two apps never
    disagree after an edit or a restart (refactor-sorting B3, card 17d7688e8ff0). A page also keeps, open or closed, the
    entries it shows that are no node, such as the Story UI's band of stories no increment delivers, by the key the page
    names each with: no change of the log names them, so they are kept as they were sent."""

    def __init__(self, page: str, open_nodes: list[OpenNode] | None = None, position: int = 0, kept_in: Path | None = None, closed_nodes: list[OpenNode] | None = None, open_entries: list[str] | None = None, closed_entries: list[str] | None = None) -> None:
        if not PAGE_NAME.match(page):
            raise PageNameRefused(page)
        self._page = page
        self._open = list(dict.fromkeys(open_nodes or []))
        self._closed = [node for node in dict.fromkeys(closed_nodes or []) if node not in self._open]
        self._open_entries = list(dict.fromkeys(open_entries or []))
        self._closed_entries = [entry for entry in dict.fromkeys(closed_entries or []) if entry not in self._open_entries]
        self._position = position
        self._kept_in = kept_in

    @property
    @data_field
    def page(self) -> str:
        """The page these are the open nodes of, such as knowledge-graph."""
        return self._page

    @property
    @data_field
    def open_nodes(self) -> list[OpenNode]:
        """Each node the page shows open, in the order it was opened."""
        return list(self._open)

    @property
    @data_field
    def closed_nodes(self) -> list[OpenNode]:
        """Each node the page shows closed, in the order it was closed."""
        return list(self._closed)

    @property
    @data_field
    def open_entries(self) -> list[str]:
        """The key of each entry that is no node the page shows open, in the order opened."""
        return list(self._open_entries)

    @property
    @data_field
    def closed_entries(self) -> list[str]:
        """The key of each entry that is no node the page shows closed, such as the Story UI's Unassigned band folded."""
        return list(self._closed_entries)

    @property
    @data_field
    def position(self) -> int:
        """The change log's position the paths were last followed to."""
        return self._position

    def opened(self, nodes: list[OpenNode]) -> OpenNodes:
        """These open nodes with each of nodes open too, and closed no longer, kept."""
        return self._shown(self._closed, self._open, nodes)

    def closed(self, nodes: list[OpenNode]) -> OpenNodes:
        """These open nodes with each of nodes closed, and open no longer, kept. A node under one closed stays open, as
        each app's tree keeps it, so it shows open again when its parent opens."""
        return self._shown(self._open, self._closed, nodes)

    def entries_opened(self, entries: list[str]) -> OpenNodes:
        """These open nodes with each of entries, entries that are no node, open too, and closed no longer, kept."""
        return self._shown(self._closed_entries, self._open_entries, entries)

    def entries_closed(self, entries: list[str]) -> OpenNodes:
        """These open nodes with each of entries, entries that are no node, closed, and open no longer, kept."""
        return self._shown(self._open_entries, self._closed_entries, entries)

    def _shown(self, left: list, joined: list, nodes: list) -> OpenNodes:
        """Each of nodes taken out of left and added to joined, kept when that changed either."""
        named = list(dict.fromkeys(nodes))
        taken = [node for node in left if node in set(named)]
        added = [node for node in named if node not in joined]
        if not taken and not added:
            return self
        left[:] = [node for node in left if node not in set(taken)]
        joined.extend(added)
        self._kept()
        return self

    def followed(self, changes: ChangeLog) -> OpenNodes:
        """These open nodes after every change the log holds past the position they were followed to: each path where
        the change left its node, a node removed, or under one removed, let go; kept only when a path changed, since
        the changes past the position kept move none of the paths kept, so following them again after a restart moves
        none either."""
        last = changes.last_position
        if last == self._position:
            return self
        open_nodes: list[OpenNode] = list(self._open)
        closed_nodes: list[OpenNode] = list(self._closed)
        for change in changes.after(self._position):
            open_nodes = _after(change, open_nodes)
            closed_nodes = _after(change, closed_nodes)
        followed_open, followed_closed = list(dict.fromkeys(open_nodes)), list(dict.fromkeys(closed_nodes))
        self._position = last
        if followed_open != self._open or followed_closed != self._closed:
            self._open, self._closed = followed_open, followed_closed
            self._kept()
        return self

    def _kept(self) -> None:
        if self._kept_in is None:
            return
        self._kept_in.parent.mkdir(parents=True, exist_ok=True)
        self._kept_in.write_text(json.dumps({"open_nodes": _written(self._open), "closed_nodes": _written(self._closed), "open_entries": self._open_entries, "closed_entries": self._closed_entries, "position": self._position}, indent=2), encoding="utf-8")

    @classmethod
    def kept(cls, page: str, folder: Path, position: int) -> OpenNodes:
        """The open nodes of page as folder keeps them, ``{page}.json``; none open, followed from position, when folder
        keeps none. A file kept before pages kept closed nodes, or entries that are no node, reads with none of those; one that no longer reads as written
        is refused, naming it (OpenNodesUnreadable)."""
        if not PAGE_NAME.match(page):
            raise PageNameRefused(page)
        file = folder / f"{page}.json"
        if not file.is_file():
            return cls(page, [], position, file)
        try:
            held = json.loads(file.read_text(encoding="utf-8"))
            return cls(page, _read(held["open_nodes"]), int(held["position"]), file, _read(held.get("closed_nodes", [])), _entries(held.get("open_entries", [])), _entries(held.get("closed_entries", [])))
        except (ValueError, KeyError, TypeError) as unread:
            raise OpenNodesUnreadable(file, str(unread)) from unread


def _after(change, nodes: list[OpenNode]) -> list[OpenNode]:
    """nodes as change leaves them, each one it removed let go."""
    return [after for after in (node.after(change) for node in nodes) if after is not None]


def _written(nodes: list[OpenNode]) -> list[dict[str, str]]:
    return [{"practice": node.practice, "path": node.path} for node in nodes]


def _entries(held: list) -> list[str]:
    """The keys of entries that are no node, as kept; any that is not a key refused (OpenNodes.kept reads the failure)."""
    if not isinstance(held, list) or not all(isinstance(entry, str) for entry in held):
        raise ValueError(f"entries are kept as a list of keys, not {held!r}")
    return list(held)


def _read(held: list[dict]) -> list[OpenNode]:
    return [OpenNode(str(node["practice"]), str(node["path"])) for node in held]


class PagesOpenNodes:
    """The open nodes of every page of one session, each kept in its own file in the session's work folder
    (``open-nodes/{page}.json``), so they outlast a restart of the cdd server and a page opened again shows its nodes
    as it left them; read once a page first asks, then held."""

    def __init__(self, folder: Path | None, changes: ChangeLog) -> None:
        self._folder = folder
        self._changes = changes
        self._pages: dict[str, OpenNodes] = {}

    def of(self, page: str) -> OpenNodes:
        """The open nodes of page, followed through every change logged since it last asked."""
        held = self._pages.get(page)
        if held is None:
            held = OpenNodes.kept(page, self._folder, self._changes.last_position) if self._folder is not None else OpenNodes(page, [], self._changes.last_position)
            self._pages[page] = held
        return held.followed(self._changes)
