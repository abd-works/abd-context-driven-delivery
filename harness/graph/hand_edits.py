"""HandEdits. The node edits a person made by hand in a file, found when the graph reads the file again, and made in
every other format as the node tool would have made them: a hand edit is a node edit like any other, in every practice."""

from __future__ import annotations

from collections import ChainMap
from dataclasses import dataclass, replace
import inspect
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.change_log import HAND_EDITS_MAKING, ChangeSource, FidelityFormat, NodeChange
from harness.annotations.name import Name
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.graph import Graph, Node
    from harness.graph.persistent_node import PersistentNode
    from harness.guidance.guidance import FidelityGuidance


@dataclass(frozen=True)
class NodeHeld:
    """One node as one file holds it: its practice, type, path and name, the line it starts on in that file, which
    gives its place among its siblings there, and what its parent's add tool takes to make it as it stands there
    (``PersistentNode.added_with``), such as a step's keyword or a member's declaration."""

    practice: str
    type: str
    path: str
    name: str
    line: int
    added_with: tuple[tuple[str, str], ...] = ()

    @property
    def parent_path(self) -> str:
        return self.path.rpartition("/")[0]

    @property
    def depth(self) -> int:
        return self.path.count("/")

    def under_renamed(self, renamed: dict[str, str]) -> NodeHeld:
        """This node at the path the renames already found give it, the old path of each node renamed above it
        replaced by its new one, so a node under a renamed node is compared at the path the rename leaves it."""
        for old, new in renamed.items():
            if self.path.startswith(f"{old}/"):
                return replace(self, path=new + self.path[len(old):])
        return self


@dataclass(frozen=True)
class HandRename:
    """One node a person renamed by hand in file: the one node gone and the one node new at the same place among the
    siblings of one type under one parent."""

    file: str
    was: NodeHeld
    now: NodeHeld

    @property
    def said(self) -> str:
        return f"{self.was.type} {self.was.path} renamed by hand to {self.now.name} in {self.file}"


@dataclass(frozen=True)
class HandRemoval:
    """One node a person took out by hand in file, with every node under it: only nodes gone, and none new, among the
    siblings of one type under one parent."""

    file: str
    was: NodeHeld

    @property
    def said(self) -> str:
        return f"{self.was.type} {self.was.path} removed by hand in {self.file}"


@dataclass(frozen=True)
class HandAdd:
    """One node a person added by hand in file: only nodes new, and none gone, among the siblings of one type under one
    parent, with the path of the sibling held already that it now stands just before (before), empty when it is
    last."""

    file: str
    now: NodeHeld
    before: str = ""

    @property
    def said(self) -> str:
        return f"{self.now.type} {self.now.path} added by hand in {self.file}"


@dataclass(frozen=True)
class HandMove:
    """One node a person moved by hand in file among its siblings of one type under one parent, every one of them kept
    at its path: the node now, and the path of the sibling it now stands just before (before)."""

    file: str
    now: NodeHeld
    before: str

    @property
    def said(self) -> str:
        return f"{self.now.type} {self.now.path} moved by hand before {self.before} in {self.file}"


@dataclass(frozen=True)
class HandEditsTooMany:
    """More nodes a person changed by hand in file at once than the largest batch of node edits the speed targets hold
    (``LARGEST_BATCH``), such as a story map pasted over another: carried one edit at a time they would hold the refresh
    for minutes, so none is sent to the other formats."""

    file: str
    count: int

    @property
    def said(self) -> str:
        return f"{self.count} nodes in {self.file} changed by hand at once, more than the {LARGEST_BATCH} one batch of node edits carries, and not sent to the other formats: make the edits through the node tools, in batches of {LARGEST_BATCH} at most"


# The largest batch of node edits the scenarios of Keep Node Edit In Change Log hold to a speed target.
LARGEST_BATCH = 50


@dataclass(frozen=True)
class HandEditUnmatched:
    """Nodes a person changed by hand under one parent in file whose place does not settle which edit it was, such as
    two renamed at once or a rename beside a move, which no other format is sent: never guessed by their words
    (graph-identity.md)."""

    file: str
    type: str
    parent_path: str
    gone: tuple[str, ...]
    new: tuple[str, ...]

    @property
    def said(self) -> str:
        gone = ", ".join(self.gone) or "none"
        new = ", ".join(self.new) or "none"
        return f"{self.type} nodes under {self.parent_path or 'the top'} in {self.file} changed by hand and not sent to the other formats, their places not telling which edit it was: gone {gone}; new {new}"


class FileNodesHeld:
    """The nodes each of some files holds, by practice and file, taken before the graph reads those files again and
    after, which tells what a person changed in them by hand. A node the practice holds by the name a file's text gives
    it, the file not read yet, says nothing of what the file holds, so it is left out."""

    def __init__(self, held: dict[tuple[str, str], list[NodeHeld]]) -> None:
        self._held = held

    @classmethod
    def of(cls, graph: Graph, files: list[Path]) -> FileNodesHeld:
        """The nodes the graph's open practices hold in files, each absolute."""
        held: dict[tuple[str, str], list[NodeHeld]] = {}
        for practice in graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            for file in in_graph.loading.from_root(files):
                nodes = [_held(node, practice.key, file) for node in in_graph.naming_lines_of(file) if not node.is_named_only]
                if nodes:
                    held[(practice.key, file)] = [node for node in nodes if node is not None]
        return cls(held)

    def edits_since(self, before: FileNodesHeld) -> HandEditsFound:
        """What a person changed by hand in each file between before and these nodes: a file before holds no node of,
        read for the first time, changed nothing."""
        found = HandEditsFound()
        for key, was in before._held.items():
            found.compare(key[1], was, self._held.get(key, []))
        return found


def _held(node: Node, practice: str, file: str) -> NodeHeld | None:
    place = node.place_in(file)
    if place is None:
        return None
    added_with = getattr(node, "added_with", {})
    return NodeHeld(practice, node.type, node.path, node.name, place.line or 0, tuple(added_with.items()))


class HandEditsFound:
    """The renames, removals, adds and moves a person made by hand, and the changes whose place does not settle which
    edit they were."""

    def __init__(self) -> None:
        self.renames: list[HandRename] = []
        self.removals: list[HandRemoval] = []
        self.adds: list[HandAdd] = []
        self.moves: list[HandMove] = []
        self.unmatched: list[HandEditUnmatched | HandEditsTooMany] = []
        self._unsettled: set[str] = set()

    @property
    def any_made(self) -> bool:
        """Whether a hand edit was found that the other formats are sent."""
        return bool(self.renames or self.removals or self.adds or self.moves)

    def compare(self, file: str, was: list[NodeHeld], now: list[NodeHeld]) -> None:
        """Find what changed in file from was to now, shallowest first: under each parent, the siblings of each type in
        the order of their lines, one gone and one new at the same place being a rename, which the nodes under it then
        follow, only nodes gone being removals, which take the nodes under them out with them, and only nodes new being
        adds, each placed before the next sibling held already. With none new or gone, a node whose name changed at the
        path it keeps, as a step's text, is a rename, and siblings in a new order are moves. A change whose places do not
        settle which edit it was, such as a node at a path another held under another name beside a node new or gone,
        is told, and the nodes under it left as they are. More edits than one batch carries are told, and none is
        made."""
        counts = (len(self.renames), len(self.removals), len(self.adds), len(self.moves))
        self._compared(file, was, now)
        found = len(self.renames) + len(self.removals) + len(self.adds) + len(self.moves) - sum(counts)
        if found > LARGEST_BATCH:
            del self.renames[counts[0]:], self.removals[counts[1]:], self.adds[counts[2]:], self.moves[counts[3]:]
            self.unmatched.append(HandEditsTooMany(file, found))

    def _compared(self, file: str, was: list[NodeHeld], now: list[NodeHeld]) -> None:
        renamed: dict[str, str] = {}
        removed: set[str] = set()
        self._unsettled = set()
        for depth in sorted({node.depth for node in (*was, *now)}):
            before = [held for node in was if node.depth == depth and not _under_any(held := node.under_renamed(renamed), removed | self._unsettled)]
            after = [node for node in now if node.depth == depth and not _under_any(node, self._unsettled)]
            for key in dict.fromkeys((node.type, node.parent_path) for node in (*before, *after)):
                self._compare_siblings(file, key, [n for n in before if (n.type, n.parent_path) == key], [n for n in after if (n.type, n.parent_path) == key], renamed, removed)

    def _compare_siblings(self, file: str, key: tuple[str, str], before: list[NodeHeld], after: list[NodeHeld], renamed: dict[str, str], removed: set[str]) -> None:
        before, after = sorted(before, key=lambda node: node.line), sorted(after, key=lambda node: node.line)
        before_paths, after_paths = {node.path for node in before}, {node.path for node in after}
        gone = [node for node in before if node.path not in after_paths]
        new = [node for node in after if node.path not in before_paths]
        if not gone and not new:
            self._kept_paths_compared(file, key, before, after)
            return
        if _named_otherwise(before, after):
            self._told(file, key, gone, new)
            return
        if len(gone) == 1 and len(new) == 1 and before.index(gone[0]) == after.index(new[0]) and gone[0].name != new[0].name:
            self.renames.append(HandRename(file, gone[0], new[0]))
            renamed[gone[0].path] = new[0].path
            return
        if not new:
            self.removals.extend(HandRemoval(file, node) for node in gone)
            removed.update(node.path for node in gone)
            return
        if not gone:
            self.adds.extend(HandAdd(file, node, _next_held(node, after, before_paths)) for node in new)
            return
        self._told(file, key, gone, new)

    def _kept_paths_compared(self, file: str, key: tuple[str, str], before: list[NodeHeld], after: list[NodeHeld]) -> None:
        """Find what changed among siblings that keep every path, each list in the order of its lines: a node whose name
        changed at its path is renamed, as a step whose text changed, and the nodes not in the longest run kept in
        their order, which ends at the last sibling, are moved, each before the sibling it now stands before. Siblings
        sharing one path, as a member and its private twin do (``_check_in`` and ``check_in`` at ``.../check-in``), are
        told apart by their names: the same names at that path are no change, other names there are told, since their
        path cannot say which was renamed. Compared by path alone, an unchanged pair was logged as a rename of one to
        the other (card 39467bf3015e)."""
        names_before, names_after = _names_at(before), _names_at(after)
        shared = [path for path, names in names_before.items() if len(names) > 1 or len(names_after[path]) > 1]
        if any(sorted(names_before[path]) != sorted(names_after[path]) for path in shared):
            self._told(file, key, [node for node in before if node.path in shared], [node for node in after if node.path in shared])
            return
        self.renames.extend(HandRename(file, replace(node, name=names_before[node.path][0]), node) for node in after if node.path not in shared and names_before[node.path][0] != node.name)
        # Siblings sharing a path are left out of the moves: a move names the sibling it goes before by its path, which
        # says neither of them, so a swap of the pair was a node moved before itself.
        before, after = [node for node in before if node.path not in shared], [node for node in after if node.path not in shared]
        order = [node.path for node in before]
        if order == [node.path for node in after]:
            return
        kept = _kept_in_order([order.index(node.path) for node in after])
        self.moves.extend(HandMove(file, after[at], after[at + 1].path) for at in reversed(range(len(after))) if at not in kept)

    def _told(self, file: str, key: tuple[str, str], gone: list[NodeHeld], new: list[NodeHeld]) -> None:
        """Tell the change under one parent whose places do not settle which edit it was, and leave the nodes under it
        as they are."""
        self.unmatched.append(HandEditUnmatched(file, key[0], key[1], tuple(node.name for node in gone), tuple(node.name for node in new)))
        self._unsettled.update(node.path for node in (*gone, *new))

    @property
    def said(self) -> list[str]:
        return [each.said for each in (*self.renames, *self.removals, *self.adds, *self.moves, *self.unmatched)]


def _named_otherwise(before: list[NodeHeld], after: list[NodeHeld]) -> bool:
    """Whether a node after holds a path a node before held under another name, and none under its own: a node whose
    path its place gives, as a step's does, shows a node put before it so, which no add or removal alone tells."""
    names = _names_at(before)
    return any(node.path in names and node.name not in names[node.path] for node in after)


def _names_at(nodes: list[NodeHeld]) -> dict[str, list[str]]:
    """The names nodes hold at each path, in the order of their lines: more than one where siblings share a path."""
    names: dict[str, list[str]] = {}
    for node in nodes:
        names.setdefault(node.path, []).append(node.name)
    return names


def _kept_in_order(places: list[int]) -> set[int]:
    """The indexes of the longest run of places that rises, as the siblings that kept their order do, among those that
    end at the last place, so every node moved has a sibling after it to be moved before: what stays where it was."""
    longest = [1] * len(places)
    previous = [-1] * len(places)
    for at, place in enumerate(places):
        for earlier in range(at):
            # The later of two runs alike is kept, so of two siblings swapped the one now first is moved before the other.
            if places[earlier] < place and longest[earlier] + 1 >= longest[at]:
                longest[at], previous[at] = longest[earlier] + 1, earlier
    kept, at = set(), len(places) - 1
    while at >= 0:
        kept.add(at)
        at = previous[at]
    return kept


def _next_held(node: NodeHeld, after: list[NodeHeld], held: set[str]) -> str:
    """The path of the first sibling after node, in after's order, that was held before the edit (held); empty when
    none is, node then being added last."""
    return next((each.path for each in after[after.index(node) + 1:] if each.path in held), "")


def _under_any(node: NodeHeld, paths: set[str]) -> bool:
    """Whether node stands under one of paths."""
    return any(node.path.startswith(f"{path}/") for path in paths)


class HandEdits:
    """The hand edits a refresh of the graph found, made as node edits: each rename, removal or add kept in the change log as
    its tool keeps one, said to be made by a hand edit, held already by the file the person changed, and written in
    every other format that holds the node at its old path, by that node's own replay of the change, as graph.synch
    writes a format behind on it. A format that holds no node there, such as a drawing, takes it from graph.synch."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def made(self, found: HandEditsFound) -> None:
        """Make each rename found as the node tool that renames such a node makes it: the tool of the node that holds it
        as a part, such as a class's ``rename_member`` for an operation, else the node's own ``rename``; then each
        removal as the node's own ``remove`` makes it; then each add as its parent's add tool makes it; then each move
        as the node's own ``move_before`` makes it."""
        with HAND_EDITS_MAKING.making():
            self._renames_made(found)
            for removal in found.removals:
                self._removed(removal, found)
            self._adds_made(found)
            moves, found.moves = found.moves, []
            for move in moves:
                if self._moved(move):
                    found.moves.append(move)
                else:
                    found.unmatched.append(HandEditUnmatched(move.file, move.now.type, move.now.parent_path, (move.now.name,), (move.now.name,)))

    def _moved(self, move: HandMove) -> bool:
        """Keep the move as the node's move tool keeps one: the tool of the node holding it as a part that moves such a
        part before another, as ``move_member_before`` an operation, else the node's own ``move_before``, on the node as
        the file the person changed holds it; then write it in every other format as graph.synch writes a format behind
        on it: whether it was made, a node no such tool moves being told."""
        now, part = move.now, _part_renaming(self._graph, move.now, move.file)
        moving = _part_tool(part[1], "move_") + "_before" if part is not None else "move_before"
        if part is not None and hasattr(part[0], moving):
            loaded = part[0].load(move.file, now.parent_path, call=self._call)
            self._kept_and_written(part[0], loaded, now.parent_path, move.file, moving, {"member": now.path, "other": move.before})
            return True
        kind = _kind_of(self._graph, now)
        if part is not None or kind is None or not hasattr(kind, moving):
            return False
        self._kept_and_written(kind, kind.load(move.file, now.path, call=self._call), now.path, move.file, moving, {"other": move.before})
        return True

    def _adds_made(self, found: HandEditsFound) -> None:
        """Make each add found, shallowest first, so a node added under a node added comes after it; a node under a part
        added, such as an operation's parameter, came with the part's declaration and is not added again."""
        parts: list[str] = []
        adds, found.adds = found.adds, []
        for add in adds:
            if any(add.now.path.startswith(f"{part}/") for part in parts):
                continue
            part = _part_renaming(self._graph, add.now, add.file)
            if part is not None:
                parts.append(add.now.path)
                made = self._part_added(part[0], _part_tool(part[1], "new_"), add)
            else:
                made = self._added(add)
            if made:
                found.adds.append(add)
            else:
                found.unmatched.append(HandEditUnmatched(add.file, add.now.type, add.now.parent_path, (), (add.now.name,)))

    def _added(self, add: HandAdd) -> bool:
        """Keep the add as the parent's add tool keeps one: the tool its kind names for a child of the node's type
        (``_adding_tool``), given what it takes of the node's ``added_with`` and, when the node is not last, the sibling
        it stands before. An add the tool cannot make so, such as a step put between two, whose place the tool does not
        take, is told, never guessed: whether it was made."""
        now = add.now
        kind = _parent_kind(self._graph, now)
        tool = _adding_tool(kind, now.type) if kind is not None else None
        arguments = _arguments_of(kind, tool, now, add.before) if tool is not None else None
        if arguments is None:
            return False
        loaded = kind.load(add.file, now.parent_path, call=self._call)
        self._kept_and_written(kind, loaded, now.parent_path, add.file, tool, arguments)
        return True

    def _part_added(self, holder: type[PersistentNode], tool: str, add: HandAdd) -> bool:
        """Keep the add of a part as tool, the holder's tool that adds it, keeps one, on the node holding it in the file
        the person changed; then, when it is not last, the holder's tool that moves such a part before another, as
        ``move_member_before`` moves an operation, so every other format puts it where the person put it: whether it was
        made."""
        now = add.now
        arguments = _arguments_of(holder, tool, now, "")
        if arguments is None:
            return False
        loaded = holder.load(add.file, now.parent_path, call=self._call)
        self._kept_and_written(holder, loaded, now.parent_path, add.file, tool, arguments)
        moving = tool.replace("new_", "move_", 1) + "_before"
        if add.before and hasattr(holder, moving):
            self._kept_and_written(holder, loaded, now.parent_path, add.file, moving, {"member": now.path, "other": add.before})
        return True

    def _kept_and_written(self, kind: type[PersistentNode], loaded: PersistentNode, path: str, file: str, tool: str, arguments: dict[str, str]) -> None:
        """Keep tool's change on loaded, a node of kind as file holds it, in the change log as made by a hand edit, held
        already by the fidelity whose file the person changed, then write it in every other format as graph.synch writes
        a format behind on it. Every fidelity writing it in the file's format holds it, as an add made by the tool in that
        format is held by each: an add writes the node's lines in the one file that holds its parent's children."""
        change = NodeChange(f"{kind.__module__}.{kind.__qualname__}", path, file, tool, arguments, ChangeSource.HAND_EDIT, node_name=loaded.name, practice=loaded.practice_key, named_before=loaded.names_before_edit(tool, arguments))
        logged = self._graph.changes.append(change)
        self._wrote(loaded, Format.from_extension(Path(file).suffix).name, logged)
        self._graph.change_written_in_every_format(logged, self._call)

    def _renames_made(self, found: HandEditsFound) -> None:
            for rename in found.renames:
                part = _part_renaming(self._graph, rename.was, rename.file)
                if part is not None:
                    self._part_renamed(*part, rename)
                    continue
                kind = _kind_of(self._graph, rename.was, named=rename.was.path != rename.now.path)
                if kind is None:
                    found.unmatched.append(HandEditUnmatched(rename.file, rename.was.type, rename.was.parent_path, (rename.was.name,), (rename.now.name,)))
                    continue
                self._renamed(kind, rename)

    def _renamed(self, kind: type[PersistentNode], rename: HandRename) -> None:
        """Keep the rename as kind's rename tool keeps one, held already by the fidelity whose file the person changed,
        then write it in every other format as graph.synch writes a format behind on it, which reads the files that hold
        the node by its old name first, on a graph opened by names too."""
        graph, was, now = self._graph, rename.was, rename.now
        change = NodeChange(f"{kind.__module__}.{kind.__qualname__}", was.path, rename.file, "rename", {"name": _renamed_to(kind, now)}, ChangeSource.HAND_EDIT, node_name=was.name, practice=was.practice, new_path=now.path)
        logged = graph.changes.append(change)
        held = Format.from_extension(Path(rename.file).suffix).name
        renamed = kind.load(rename.file, now.path, call=self._call)
        for each in _fidelities_of_file(renamed, rename.file, held):
            graph.changes.wrote(FidelityFormat.of(each, held), logged.position)
        self._names_left_written(kind, logged)
        graph.change_written_in_every_format(logged, self._call)

    def _removed(self, removal: HandRemoval, found: HandEditsFound) -> None:
        """Keep the removal as the node's remove tool keeps one, with the code files, cards and drawings that held it
        (``PersistentNode.with_places_kept``), held already by the fidelity whose file the person changed, then write it
        in every other format as graph.synch writes a format behind on it. The node is loaded from a file of another
        format that holds it still, since the file the person changed holds it no longer; one no other file holds was
        written nowhere else, and is left as it is."""
        graph, was = self._graph, removal.was
        part = _part_renaming(graph, was, removal.file)
        if part is not None and hasattr(part[0], _part_tool(part[1], "remove_")):
            self._part_removed(part[0], _part_tool(part[1], "remove_"), removal)
            return
        kind, place = _kind_of(graph, was), _place_elsewhere(graph, was, removal.file)
        if kind is None or place is None:
            if kind is None:
                found.unmatched.append(HandEditUnmatched(removal.file, was.type, was.parent_path, (was.name,), ()))
            return
        loaded = kind.load(place, was.path, call=self._call)
        change = NodeChange(f"{kind.__module__}.{kind.__qualname__}", was.path, removal.file, "remove", {}, ChangeSource.HAND_EDIT, node_name=was.name, practice=was.practice)
        logged = graph.changes.append(loaded.with_places_kept(change))
        held = Format.from_extension(Path(removal.file).suffix).name
        for each in _fidelities_of_file(loaded, removal.file, held):
            graph.changes.wrote(FidelityFormat.of(each, held), logged.position)
        graph.change_written_in_every_format(logged, self._call)

    def _part_removed(self, holder: type[PersistentNode], tool: str, removal: HandRemoval) -> None:
        """Keep the removal of a part as tool, the holder's tool that removes it, keeps one, on the node holding it in
        the file the person changed, which holds it no longer; then write it in every other format as graph.synch writes
        a format behind on it."""
        graph, was = self._graph, removal.was
        loaded = holder.load(removal.file, was.parent_path, call=self._call)
        change = NodeChange(f"{holder.__module__}.{holder.__qualname__}", was.parent_path, removal.file, tool, {"member": was.path}, ChangeSource.HAND_EDIT, node_name=loaded.name, practice=was.practice, named_before={"member": was.name})
        logged = graph.changes.append(change)
        self._wrote(loaded, Format.from_extension(Path(removal.file).suffix).name, logged)
        graph.change_written_in_every_format(logged, self._call)

    def _names_left_written(self, kind: type[PersistentNode], logged: NodeChange) -> None:
        """Have each code format of the rename's practice write the new name in its files that still name the node as it
        was (``PersistentNode.names_left_written``), as graph.synch does first: the read of the file the person changed,
        made before the rename was kept, left out a node only code held at the old path, such as a story only a story
        test holds once its map renamed it, which the files read again now that the log keeps the rename take back."""
        # The synch's module imports the graph's, which imports this one.
        from harness.graph.graph_synch import GraphSynch

        synch = GraphSynch(self._graph, self._call, None)
        for each in {each.format for each in self._graph.active_fidelity_formats if each.practice == logged.practice and Format(each.format).is_code}:
            with self._graph.changes.writing(logged.position):
                synch.written_and_read(kind.names_left_written(self._graph, [logged], each))

    def _part_renamed(self, holder: type[PersistentNode], tool: str, rename: HandRename) -> None:
        """Keep the rename of a part as tool, the holder's tool that renames it, keeps one, on the node holding it in the
        file the person changed, which holds it already; then write it in every other format as graph.synch writes a
        format behind on it."""
        graph, was, now = self._graph, rename.was, rename.now
        loaded = holder.load(rename.file, was.parent_path, call=self._call)
        change = NodeChange(f"{holder.__module__}.{holder.__qualname__}", was.parent_path, rename.file, tool, {"member": was.path, "name": now.name}, ChangeSource.HAND_EDIT, node_name=loaded.name, practice=was.practice, named_before={"member": was.name})
        logged = graph.changes.append(change)
        self._wrote(loaded, Format.from_extension(Path(rename.file).suffix).name, logged)
        graph.change_written_in_every_format(logged, self._call)

    @property
    def _call(self) -> ToolCall:
        """The call the refresh answers, else one in the folder the graph reads, as graph.synch replays in."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

        return CALLS_BEING_ANSWERED.current or ToolCall({}, self._graph.scope.folder)

    def _wrote(self, node: PersistentNode, format: str, change: NodeChange) -> None:
        for each in node.fidelity_formats_of(format):
            self._graph.changes.wrote(each, change.position)


def _fidelities_of_file(node: PersistentNode, file: str, format: str) -> list[FidelityGuidance]:
    """The fidelity of node's practice that writes file, which holds the hand edit already, such as the story map's
    for the map, where the scenarios' writes the same node in the same format in another file; the fidelities that
    write node in format when the practice places file at none of them."""
    at = node.persisted_on.practices.named(node.practice_key).reading.fidelity_written_at(file)
    return [each for each in node.fidelities_writing if each.name == at] or node.fidelities_writing_in(format)


def _place_elsewhere(graph: Graph, node: NodeHeld, file: str) -> str | None:
    """A file other than file that the graph holds node in, by its path: the first of its places; none when no other
    file holds it."""
    in_graph = graph.practices.named(node.practice).reading.in_graph
    places = (place.file for held in in_graph.nodes_at_path(node.path) if held.type == node.type for _format, place in held.all_places)
    return next((each for each in places if each and each != file), None)


def _kind_of(graph: Graph, node: NodeHeld, named: bool = True) -> type[PersistentNode] | None:
    """The kind of persistent node whose tools edit a node of node's practice and type, whose path its name gives
    unless named is false: the one the others of that type build on."""
    # The persistent node is a model node, whose module imports the graph's.
    from harness.graph.persistent_node import PersistentNode

    practice = type(graph.practices.named(node.practice))
    found = [kind for kind in set(PersistentNode.kinds.values()) if getattr(kind, "practice_class", None) is practice and (kind.path_names_it or not named) and kind.loads_type(node.type)]
    based = _based(found)
    return based[0] if len(based) == 1 else None


def _fact_tools(kind: type[PersistentNode]) -> ChainMap[str, str]:
    """The tool that edits each fact of kind, as its ``fact_tools`` and those of the kinds it builds on name them."""
    return ChainMap(*(vars(base)["fact_tools"] for base in kind.__mro__ if "fact_tools" in vars(base)))


def _renamed_to(kind: type[PersistentNode], node: NodeHeld) -> str:
    """What kind's ``rename`` takes to give node the name it has now: the fact its ``fact_tools`` name rename the tool
    of, as a step's text, which its name opens with its keyword; else its name."""
    fact = next((each for each, tool in _fact_tools(kind).items() if tool == "rename"), "name")
    return dict(node.added_with).get(fact, node.name)


def _part_tool(renaming: str, verb: str) -> str:
    """The name of the holder's tool that does verb to the part renaming, its tool that renames it, renames: each part's
    tools are named for it, ``rename_member`` beside ``remove_member`` and ``new_member``."""
    return renaming.replace("rename_", verb, 1)


def _parent_kind(graph: Graph, node: NodeHeld) -> type[PersistentNode] | None:
    """The kind whose tools edit the node at node's parent path, whether its path is named by its name, as a story's
    is, or by its place, as a step's is."""
    parents = graph.practices.named(node.practice).reading.in_graph.nodes_at_path(node.parent_path)
    return _kind_of(graph, replace(node, type=parents[0].type, path=node.parent_path), named=False) if parents else None


def _adding_tool(kind: type[PersistentNode], child: str) -> str | None:
    """kind's tool that adds a child of type child: its ``new_<type>``, such as ``new_scenario``, else the one its
    ``fact_tools`` name for what it is decomposed into, such as a scenario's ``new_step`` for a Then."""
    named = f"new_{Name(child).snake}"
    if hasattr(kind, named):
        return named
    tool = _fact_tools(kind).get("decomposedInto")
    return tool if tool is not None and hasattr(kind, tool) else None


def _arguments_of(kind: type[PersistentNode], tool: str, node: NodeHeld, before: str) -> dict[str, str] | None:
    """What tool of kind takes to add node as it stands: each argument it takes of the node's ``added_with``, and the
    sibling it goes before when it is not last; none when the tool lacks one it needs, or cannot take that place."""
    # The declared tools build on the persistent node, whose module imports the graph's, which imports this one.
    from harness.graph.declared_tools import PLACING

    taken = {name: parameter for name, parameter in inspect.signature(getattr(kind, tool)).parameters.items() if name != "self"}
    arguments = {name: value for name, value in node.added_with if name in taken}
    if any(name not in arguments and parameter.default is inspect.Parameter.empty for name, parameter in taken.items()):
        return None
    if not before:
        return arguments
    return {**arguments, PLACING: before} if PLACING in taken else None


def _part_renaming(graph: Graph, node: NodeHeld, file: str) -> tuple[type[PersistentNode], str] | None:
    """The kind of the node holding node as a part in file, and the tool of that kind that renames the part, as
    its ``fact_tools`` name it for the part's name (``<part>.name``), such as ``OoadClass.rename_member`` for an
    operation; none when the node is no kind's part, or its parent in the file is no such kind's."""
    # The persistent node is a model node, whose module imports the graph's.
    from harness.graph.persistent_node import PersistentNode

    in_graph = graph.practices.named(node.practice).reading.in_graph
    parents = [held for held in in_graph.nodes_at_path(node.parent_path) if held.place_in(file) is not None]
    if not parents:
        return None
    practice, part = type(graph.practices.named(node.practice)), Name(node.type).camel
    found = [kind for kind in set(PersistentNode.kinds.values()) if getattr(kind, "practice_class", None) is practice and part in getattr(kind, "part_types", ()) and kind.loads_type(parents[0].type)]
    for kind in _based(found):
        tool = _fact_tools(kind).get(f"{part}.name")
        if tool is not None:
            return kind, tool
    return None


def _based(kinds: list[type[PersistentNode]]) -> list[type[PersistentNode]]:
    """Those of kinds no other of them is a base of: the kinds the others, each a format's class, build on."""
    return [kind for kind in kinds if not any(other is not kind and issubclass(kind, other) for other in kinds)]
