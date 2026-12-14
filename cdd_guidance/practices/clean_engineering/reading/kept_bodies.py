"""The production operations of a practice as one part of the compared facts last read them, so a refresh compares again
only the operations it changed with those they can be a copy of. Comparing every body of this repository, and following
every value handed on, took a fifth of a one-file check (card 2f5349326f11)."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.source_code import CODE_LANGUAGES

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes


def source_order(node: "Node") -> tuple:
    """Where node sits among the nodes of its practice: its file, its lines, then its id, as the practice puts its nodes
    in order once it read them (``PracticeNodes.put_in_source_order``), so the first of two copies is the same one
    after a refresh as after a fresh read."""
    return (node.source.file or "", node.source.start_line, node.source.end_line, node.node_id)


def code_operations(in_graph: "PracticeNodes", among: Iterable["Node"] | None = None) -> list["Node"]:
    """The operations of the production code the graph read, or only those among the nodes given that it still holds:
    neither a spec's or test support's, nor example code's, a test double's or a prototype's, whose copy of production
    code is kept to show or try it and is no second place a production fix goes, nor one a model document describes,
    which has no body to compare."""
    operations = in_graph.nodes("Operation")
    if among is not None:
        held = set(map(id, operations))
        operations = [node for node in among if id(node) in held]
    suffixes = {suffix for language in CODE_LANGUAGES for suffix in language.suffixes}
    test_code = in_graph.practice.reading.test_code
    # Whether each file holds production code, asked once for each file rather than for each of its operations.
    production: dict[str, bool] = {}
    found: list["Node"] = []
    for node in operations:
        file = node.source.file or ""
        is_production = production.get(file)
        if is_production is None:
            is_production = production[file] = PurePosixPath(file).suffix in suffixes and not test_code.is_example_code(file)
        if is_production:
            found.append(node)
    return found


class Groups:
    """Operations under keys, each under those it was put with, so one operation is taken out of its groups without
    reading the others in them. The keys of some groups are operations themselves, by their ``id``, such as the
    operation each near copy copies (``keyed_by_operation``)."""

    def __init__(self, keyed_by_operation: bool = False) -> None:
        self._under: dict[object, dict[int, "Node"]] = {}
        self._keys: dict[int, tuple] = {}
        self._keyed_by_operation = keyed_by_operation

    def put(self, node: "Node", keys: Iterable[object]) -> tuple:
        """Put node under keys; answer them."""
        held = self._keys[id(node)] = tuple(keys)
        for key in held:
            self._under.setdefault(key, {})[id(node)] = node
        return held

    def take_out(self, node: "Node") -> tuple:
        """Take node out of every group; answer the keys it was under."""
        keys = self._keys.pop(id(node), ())
        for key in keys:
            group = self._under[key]
            group.pop(id(node), None)
            if not group:
                del self._under[key]
        return keys

    def keys_of(self, node: "Node") -> tuple:
        return self._keys.get(id(node), ())

    def under(self, key: object) -> dict[int, "Node"]:
        """The operations under key, by their ``id``."""
        return self._under.get(key, {})

    def replace(self, before: "Node", now: "Node") -> None:
        """Have now, the operation read again in before's place with what the groups read of it unchanged, stand where
        before stood: under before's keys, and, where the keys are operations, as the key before was."""
        keys = self._keys.pop(id(before), None)
        if keys is not None:
            self._keys[id(now)] = keys
            for key in keys:
                group = self._under[key]
                del group[id(before)]
                group[id(now)] = now
        if not self._keyed_by_operation or id(before) not in self._under:
            return
        members = self._under[id(now)] = self._under.pop(id(before))
        for key in members:
            self._keys[key] = tuple(id(now) if each == id(before) else each for each in self._keys[key])


class KeptOperations:
    """The production operations one part of the compared facts read, with what it keeps of them from one record to the
    next: the groups it puts them in, and what it read of each (``of_each``, by the operation's ``id``). A record
    takes the operations that went and those to read (``taken``), and says once it wrote what it found (``settled``):
    one that failed before it did, like the first one and one that reads every operation again, starts from none. A
    refresh that carries the part, not runs it, puts each operation it read again in the place of the one it replaces
    (``carried``), and once it is done the nodes touched since the last record that no record needs are let go of
    (``settle``): kept until the part next ran, a refresh of 360 files kept 11,000 to 13,000 nodes it replaced alive in a
    kept worker (card 8ec20655334b)."""

    def __init__(self, reader: str, edges_reader: str | None = None) -> None:
        self._reader = reader
        # The name it takes the nodes whose leaving edges changed by, from the practice's edges, for a part that reads
        # again the operations whose calls changed; none for a part that reads only the operations touched.
        self._edges_reader = edges_reader
        self._settled = False
        self.held: dict[int, "Node"] = {}
        self.of_each: dict[int, object] = {}
        # What the part last found of them all, by node id, when it works one answer out over every operation.
        self.found: dict[str, list] = {}
        self._groups: dict[str, Groups] = {}
        # The nodes touched since the last record that the next one reads, taken from the practice's touched nodes as a
        # refresh is done (``settle``), by their ``id``.
        self._touched: dict[int, "Node"] = {}

    def groups(self, name: str, keyed_by_operation: bool = False) -> Groups:
        """The operations grouped under name; keyed by operations when the keys are operations' ``id``."""
        return self._groups.setdefault(name, Groups(keyed_by_operation))

    def taken(self, in_graph: "PracticeNodes", whole: bool) -> "TakenOperations":
        """The operations to let go of and to read in this record: each the practice touched since the last one, and
        each whose leaving edges changed for a part that reads those, or every one when whole, or when nothing tells
        which were."""
        since = self._touched_since(in_graph)
        if whole or since is None or not self._settled:
            self._let_go_of_all()
            gone, now, is_whole = [], code_operations(in_graph), True
        else:
            gone, now, is_whole = [self.held.pop(key) for key in since if key in self.held], code_operations(in_graph, since.values()), False
        self._settled = False
        self.held.update((id(node), node) for node in now)
        return TakenOperations(gone, now, is_whole)

    def settled(self) -> None:
        """Keep what this record read for the next one."""
        self._settled = True

    def carried(self, in_graph: "PracticeNodes", pairs: list[tuple["Node", "Node"]]) -> None:
        """A refresh read each pair's second node again in the place of its first with nothing the part reads changed,
        and gave it the facts the part wrote (``FactReads.carry``): keep the second where the first was, in the
        operations held, what was read of each and the groups, so the next record need not read either again."""
        if not self._settled:
            self._let_go_of_all()
            return
        replaced: set[int] = set()
        for before, now in pairs:
            if self.held.get(id(before)) is before:
                self._replace(before, now)
                replaced.update((id(before), id(now)))
        self.settle(in_graph)
        self._touched = {key: node for key, node in self._touched.items() if key not in replaced}

    def settle(self, in_graph: "PracticeNodes") -> None:
        """Take the nodes the practice touched since the last record, keeping only those the next record reads: an
        operation held here, which it lets go of, and a node the practice still holds, which it may read again. A part
        that never kept a record, or whose last one failed, keeps nothing, as its next record reads every operation."""
        if not self._settled:
            self._let_go_of_all()
            return
        since = self._touched_since(in_graph)
        if since is None:
            self._let_go_of_all()
            return
        self._touched = {key: node for key, node in since.items() if self.held.get(key) is node or in_graph.holds_this(node)}

    def _touched_since(self, in_graph: "PracticeNodes") -> dict[int, "Node"] | None:
        """The nodes touched since the last record, those taken as a refresh was done first, then those whose leaving
        edges changed for a part that reads those; none when too many were touched to tell."""
        since = in_graph.touched.take(self._reader)
        edges = in_graph.edge_index.parents_touched.take(self._edges_reader) if self._edges_reader else {}
        kept, self._touched = self._touched, {}
        return None if since is None or edges is None else {**kept, **since, **edges}

    def _replace(self, before: "Node", now: "Node") -> None:
        self.held[id(now)] = now
        del self.held[id(before)]
        if id(before) in self.of_each:
            self.of_each[id(now)] = self.of_each.pop(id(before))
        for groups in self._groups.values():
            groups.replace(before, now)

    def _let_go_of_all(self) -> None:
        self.held, self.of_each, self.found, self._groups, self._touched = {}, {}, {}, {}, {}
        self._settled = False


class TakenOperations:
    """What one record of a part reads (``KeptOperations.taken``): the operations to let go of, those to read, an
    operation touched that the practice still holds among both, and whether those are every operation."""

    def __init__(self, gone: list["Node"], now: list["Node"], is_whole: bool) -> None:
        self.gone = gone
        self.now = now
        self.is_whole = is_whole
