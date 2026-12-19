"""StoryFilesMovedInGraph: story files a move of an epic or story took to another folder under story_tests, taken into
the knowledge graph in place: each node read from one, in every practice, read from its new place, as a read of the file
there would give it, and none of them read again (card e64ce20c93d4, #185). Reading them again read every file linked
with them in a worker, minutes on a real project, and every edit waited behind it."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph import WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.said_otherwise import SaidOtherwise
from harness.graph.node_names import NodeNames
from harness.markdown.relative_links import RELATIVE_LINK

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes

# The fact a story or epic keeps of each heading it is written under in another file (``story_map.HEADED_IN_FACT``,
# whose module imports this one).
HEADED_IN_FACT = "headed_in"

class StoryFilesMovedInGraph:
    """*StoryFilesMovedInGraph* is a move of story files, each from its old place to its new one, both absolute, made on
    what the knowledge graph holds of them. A node read from a moved file is read from the new place: its file, each
    other place it is written at in that file, and its id, which names its file. A file whose new place the graph
    already read, as a copy left at the old place with the same text, gives up the nodes read from the old place. A node
    read from a folder under the old folder the move emptied, such as the package a folder of code is, is read from the
    same folder under the new one, or given up when there is none."""

    def __init__(self, graph: Graph, moved: list[tuple[Path, Path]], folders: tuple[Path, Path], links: dict[Path, dict[str, str]] | None = None, taken_away: list[Path] | None = None, placed_anew: bool = False) -> None:
        self._graph = graph
        self.moved = moved
        self._folders = folders
        self._links = links or {}
        # Files the move took off the disk with no new place, such as a scenarios file joined to another
        # (*ScenariosFileJoined*): a node read from one is dropped, and a node written or headed in one no longer is.
        self._taken_away = taken_away or []
        # Whether the new folder gives a place to a story the graph kept under no epic, as one a move left behind.
        self._placed_anew = placed_anew
        # Each path the move names, resolved, by the path as given (``_resolved``).
        self._paths: dict[Path, Path] = {}

    def _resolved(self, path: Path) -> Path:
        """path resolved, once for the move: each moved file was resolved again for each practice and each question
        asked of it, 5,306 times for an epic of 60 sub-epics, a fifth of its rename (card d0a4d2f67de2)."""
        found = self._paths.get(path)
        if found is None:
            found = self._paths[path] = path.resolve()
        return found

    @cached_property
    def held(self) -> list[tuple[Path, Path]]:
        """Each move of a file the graph read a node from, which only it takes in place; worked out once, before the
        move is made, since each file is looked for among every node of every practice. Where stories are placed anew,
        all but a file that holds a story the graph kept placed under no epic: where the new folder places such a story
        is what a read there works out from the story map, which a move in place cannot, so its nodes kept their bare
        paths and step.rename found none of them (card d61f64bfe8b3). A rename and a move of an epic give it no place:
        it is in no story map, and its folder named its epic before too."""
        return [(old, new) for old, new in self.moved if self._is_held(old) and not (self._placed_anew and self._holds_unplaced_story(old))]

    @cached_property
    def practices(self) -> list[str]:
        """The keys of the practices whose nodes the move changes: each practice that read a node from a moved file the
        graph takes in place (``held``), or from a folder under the old folder; worked out once, before the move is
        made, as ``held`` is: a story test in code is read by Clean Engineering as well as Stories, so the graph takes the
        move in place only when some practice read what moves."""
        old_folder = self._resolved(self._folders[0])
        return [nodes.root.practice.key for nodes in self._practices() if self._changes_nodes_of(nodes, old_folder) or any(self._read_of(nodes, file) for file in self._taken_away)]

    def _changes_nodes_of(self, nodes: PracticeNodes, old_folder: Path) -> bool:
        """Whether nodes holds a node read from a moved file held, or from a folder under old_folder."""
        if any(self._read_of(nodes, old) for old, _new in self.held):
            return True
        root = self._resolved(Path(nodes.source_root))
        if not old_folder.is_relative_to(root):
            return False
        was = old_folder.relative_to(root).as_posix()
        return any(node.source is not None and _under(node.source.file or "", was) for node in nodes.nodes())

    def _is_held(self, file: Path) -> bool:
        return any(self._read_of(nodes, file) for nodes in self._practices())

    def _holds_unplaced_story(self, file: Path) -> bool:
        """Whether a Story read from file hangs under nothing in its practice."""
        for nodes in self._practices():
            stories = [node for node in self._read_of(nodes, file) if node.type == "Story"]
            if any(nodes.graph.edges.direct_parent(node) is None for node in stories):
                return True
        return False

    def made(self) -> bool:
        """Make the move of each file held in each practice that read a node from it; always taken."""
        held = self.held
        for nodes in self._practices():
            self._made_in(nodes, held)
        return True

    def _practices(self) -> list[PracticeNodes]:
        """The nodes of each practice the graph reads from a source root."""
        return [practice.reading.in_graph for practice in self._graph.practices.opened.values() if practice.reading.in_graph is not None and practice.reading.in_graph.source_root]

    def _read_of(self, nodes: PracticeNodes, file: Path) -> list[Node]:
        """Each of nodes read from file, or written at a place in it."""
        root = self._resolved(Path(nodes.source_root))
        if not self._resolved(file).is_relative_to(root):
            return []
        name = self._resolved(file).relative_to(root).as_posix()
        return [node for node in nodes.naming_lines_of(name) if (node.source is not None and node.source.file == name) or any(place[0] == name for place in (node.data.get(WRITTEN_IN_FACT) or {}).values()) or any(heading[0] == name for heading in node.data.get(HEADED_IN_FACT) or [])]

    def _made_in(self, nodes: PracticeNodes, held: list[tuple[Path, Path]]) -> None:
        root = self._resolved(Path(nodes.source_root))
        for old, new in held:
            if not (self._resolved(old).is_relative_to(root) and self._resolved(new).is_relative_to(root)):
                continue
            was, now = self._resolved(old).relative_to(root).as_posix(), self._resolved(new).relative_to(root).as_posix()
            read = self._read_of(nodes, old)
            if not read:
                continue
            if self._read_of(nodes, new):
                self._dropped(nodes, [node for node in read if node.source is not None and node.source.file == was])
                continue
            links = self._links.get(new, {})
            for node in read:
                self._read_from(nodes, node, was, now)
                # A story the map writes takes its notes and terms, links in them too, from the file that heads it.
                if links and (node.source is not None and node.source.file == now or any(heading[0] == now for heading in node.data.get(HEADED_IN_FACT) or [])):
                    _links_rewritten_in(node, links)
        self._taken_away_in(nodes, root)
        self._folders_moved_in(nodes, root)
        nodes.graph.practices.rebuild_trees([nodes.root.practice])

    def _taken_away_in(self, nodes: PracticeNodes, root: Path) -> None:
        """Drop each of nodes read from a file taken away, and have each other one written or headed in it no longer
        name it, so no edit later writes to a file that is gone."""
        for file in self._taken_away:
            if not self._resolved(file).is_relative_to(root):
                continue
            gone = self._resolved(file).relative_to(root).as_posix()
            named = nodes.naming_lines_of(gone)
            self._dropped(nodes, [node for node in named if node.source is not None and node.source.file == gone])
            for node in [node for node in named if node.source is None or node.source.file != gone]:
                _fact_left_naming(node, WRITTEN_IN_FACT, {name: place for name, place in (node.data.get(WRITTEN_IN_FACT) or {}).items() if place[0] != gone})
                _fact_left_naming(node, HEADED_IN_FACT, [heading for heading in node.data.get(HEADED_IN_FACT) or [] if heading[0] != gone])
                node.files_changed()

    def _folders_moved_in(self, nodes: PracticeNodes, root: Path) -> None:
        """Have each of nodes read from a folder under the old folder that is gone now read from the same folder under
        the new one, or dropped when the new one holds none, or another node is read from it already."""
        old, new = (self._resolved(folder) for folder in self._folders)
        if not (old.is_relative_to(root) and new.is_relative_to(root)):
            return
        was, now = old.relative_to(root).as_posix(), new.relative_to(root).as_posix()
        gone = [node for node in nodes.nodes() if node.source is not None and _under(node.source.file or "", was) and not (root / node.source.file).exists()]
        held = {node.source.file for node in nodes.nodes() if node.source is not None}
        dropped = []
        for node in gone:
            there = now + node.source.file[len(was):]
            if (root / there).is_dir() and there not in held:
                self._read_from(nodes, node, node.source.file, there)
            else:
                dropped.append(node)
        if dropped:
            self._dropped(nodes, dropped)

    def _read_from(self, nodes: PracticeNodes, node: Node, was: str, now: str) -> None:
        """Have node read from now where it was read from was: its file, the places it is written at in that file, and
        its id, held again by the practice under the id a read of now gives it."""
        if node.source.file == was:
            node.source.file = now
            node.files_changed()
        places = node.data.get(WRITTEN_IN_FACT) or {}
        if any(place[0] == was for place in places.values()):
            node.set_fact(WRITTEN_IN_FACT, {name: [now, *place[1:]] if place[0] == was else place for name, place in places.items()})
        headings = node.data.get(HEADED_IN_FACT) or []
        if any(heading[0] == was for heading in headings):
            node.set_fact(HEADED_IN_FACT, [[now, *heading[1:]] if heading[0] == was else heading for heading in headings])
        SaidOtherwise(node).keep_moved(was, now)
        if was in node.node_id:
            nodes.release(node)
            node.node_id = node.node_id.replace(was, now)
            nodes.hold(node)
        node.forget_paths()

    def _dropped(self, nodes: PracticeNodes, dropped: list[Node]) -> None:
        """Drop dropped, with every edge of every practice joining one of them, each found by node (#203)."""
        for practice in self._graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop_touching(dropped)
        nodes.drop(dropped)


class StoryLinksMovedInGraph:
    """*StoryLinksMovedInGraph* is the rewrite of the links a file of the knowledge graph writes to story files or
    headings an edit moved or renamed (``links_led``), such as the story map's link from each story to its scenarios file, made on what the graph
    holds of that file: each node read from it writes the new targets, as a read of the file would give it, and the
    file is not read again, since a story map read again reads every story file with it (card eadf8b9128b7)."""

    def __init__(self, graph: Graph, file: Path, links: dict[str, str]) -> None:
        self._graph = graph
        self._file = file
        self._links = links

    @property
    def practices(self) -> list[str]:
        """The keys of the practices whose nodes the rewrite changes: each that read a node from the file."""
        return [key for key, practice in self._graph.practices.opened.items() if self._read_from_file(practice.reading.in_graph)]

    def _read_from_file(self, nodes: PracticeNodes | None) -> list[Node]:
        """Each of nodes read from the file or headed in it, such as a story of the map, which takes its notes and terms
        from the scenarios file that heads it; none for a practice that reads nothing from a source root holding it."""
        if nodes is None or not nodes.source_root or not self._file.resolve().is_relative_to(Path(nodes.source_root).resolve()):
            return []
        name = self._file.resolve().relative_to(Path(nodes.source_root).resolve()).as_posix()
        return [node for node in nodes.naming_lines_of(name) if node.source is not None and node.source.file == name or any(heading[0] == name for heading in node.data.get(HEADED_IN_FACT) or [])]

    def made(self) -> bool:
        """Rewrite the links in each node read from the file, in each practice that read one, and have each forget the
        text it read of the file, so a later linking of the file, as a refresh of a file it links to makes, reads the
        links the file writes now rather than report the old ones missing (card e208ac102b89); always taken."""
        for practice in self._graph.practices.opened.values():
            for node in self._read_from_file(practice.reading.in_graph):
                _links_rewritten_in(node, self._links)
                if node.source is not None:
                    node.source.forget_text()
        return True


def _fact_left_naming(node: Node, fact: str, kept: dict | list) -> None:
    """Keep kept as node's fact, what it named but a file taken away; the fact forgotten once it names nothing."""
    if kept:
        node.set_fact(fact, kept)
    elif node.has_fact(fact):
        node.forget_fact(fact)


def _under(file: str, folder: str) -> bool:
    """Whether file, a path from a practice's source root, is folder or lies under it."""
    return file == folder or file.startswith(f"{folder}/")


def _links_rewritten_in(node: Node, links: dict[str, str]) -> None:
    """Have node write each relative link its moved file rewrote (``links``, old target to new) as the file now writes
    it, as a read of the file there would give it: in its name, its facts, and what it keeps of what it was read with,
    such as the line a markdown step was read from, which its words with their links are worked out from."""
    name = _value_rewritten(node.name, links)
    if name != node.name:
        NodeNames(node.practice.reading.in_graph).call(node, name)
    for attribute, value in list(vars(node).items()):
        if attribute in _NOT_REWRITTEN:
            continue
        rewritten = _value_rewritten(value, links)
        if rewritten is not value:
            setattr(node, attribute, rewritten)
    for fact, value in list(node.data.items()):
        rewritten = _value_rewritten(value, links)
        if rewritten is not value:
            node.set_fact(fact, rewritten)


_NOT_REWRITTEN = frozenset({"name", "node_id", "data"})
"""What a node keeps that the rewrite leaves: its name, which ``NodeNames`` changes, its id, and its facts, which
``set_fact`` changes."""


def _target_rewritten(target: str, anchor: str, links: dict[str, str]) -> str:
    """The link target, with its anchor, ``#`` and all, or none, as links writes it now: the whole of it, where links
    names it with its anchor, else its file alone; as it is when links names neither."""
    return links.get(f"{target}{anchor}") or f"{links.get(target, target)}{anchor}"


def _value_rewritten(value, links: dict[str, str]):
    """value, a fact, a name or what a node keeps, with each link target in links written as its new target; value
    itself when it writes none of them, so a list of nodes, or any value the rewrite does not change, stays the one the
    node holds."""
    if isinstance(value, str):
        if "](" not in value:
            # A link's target kept alone, as a term's is with its anchor (``term_targets``).
            target, mark, anchor = value.partition("#")
            rewritten = _target_rewritten(target, f"{mark}{anchor}", links)
            return value if rewritten == value else rewritten
        rewritten = RELATIVE_LINK.sub(lambda link: f"]({_target_rewritten(link.group('target'), link.group('anchor') or '', links)})", value)
        return value if rewritten == value else rewritten
    if isinstance(value, (list, tuple)):
        each = [_value_rewritten(item, links) for item in value]
        if all(new is old for new, old in zip(each, value)):
            return value
        # A named tuple, such as the line of an example's row, is made from its fields, not from one list of them.
        return type(value)._make(each) if hasattr(value, "_make") else type(value)(each)
    if isinstance(value, dict):
        each = {key: _value_rewritten(item, links) for key, item in value.items()}
        return value if all(each[key] is item for key, item in value.items()) else each
    return value
