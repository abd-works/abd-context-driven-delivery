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
    reading the others in them."""

    def __init__(self) -> None:
        self._under: dict[object, dict[int, "Node"]] = {}
        self._keys: dict[int, tuple] = {}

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


class KeptOperations:
    """The production operations one part of the compared facts read, with what it keeps of them from one record to the
    next: the groups it puts them in, and what it read of each (``of_each``, by the operation's ``id``). A record
    takes the operations that went and those to read (``taken``), and says once it wrote what it found (``settled``):
    one that failed before it did, like the first one and one that reads every operation again, starts from none."""

    def __init__(self, reader: str) -> None:
        self._reader = reader
        self._settled = False
        self.held: dict[int, "Node"] = {}
        self.of_each: dict[int, object] = {}
        # What the part last found of them all, by node id, when it works one answer out over every operation.
        self.found: dict[str, list] = {}
        self._groups: dict[str, Groups] = {}

    def groups(self, name: str) -> Groups:
        """The operations grouped under name."""
        return self._groups.setdefault(name, Groups())

    def taken(self, in_graph: "PracticeNodes", whole: bool, touched: dict[int, "Node"] | None = None) -> "TakenOperations":
        """The operations to let go of and to read in this record: each the practice touched since the last one, with
        touched besides, or every one when whole, or when nothing tells which were."""
        since = in_graph.touched.take(self._reader)
        if whole or since is None or not self._settled:
            self.held, self.of_each, self.found, self._groups = {}, {}, {}, {}
            gone, now, is_whole = [], code_operations(in_graph), True
        else:
            since = {**since, **(touched or {})}
            gone, now, is_whole = [self.held.pop(key) for key in since if key in self.held], code_operations(in_graph, since.values()), False
        self._settled = False
        self.held.update((id(node), node) for node in now)
        return TakenOperations(gone, now, is_whole)

    def settled(self) -> None:
        """Keep what this record read for the next one."""
        self._settled = True


class TakenOperations:
    """What one record of a part reads (``KeptOperations.taken``): the operations to let go of, those to read, an
    operation touched that the practice still holds among both, and whether those are every operation."""

    def __init__(self, gone: list["Node"], now: list["Node"], is_whole: bool) -> None:
        self.gone = gone
        self.now = now
        self.is_whole = is_whole
