"""NodesByFile. One practice's nodes by the files they name lines of, by which an edit that adds or takes out lines finds
the nodes to move."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

# How many nodes may change before every node is gathered again, so a load or a refresh of a whole practice, after which
# nobody may ask, keeps no long list of nodes, some of them dropped.
_MANY_CHANGED = 4096


class NodesByFile:
    """*NodesByFile* holds the nodes of one practice by each file they name lines of: the file a node is read from, and
    each file a fact of it places it in (``PracticeReading.facts_naming_lines``). They are gathered from every node once,
    then kept: a node held, let go of, or given another source or place is told to it (``changed``), and only those nodes
    are looked at again when a file is next asked for. Each node is asked whether it still names the file before it is
    answered, so one that left the file is never answered."""

    def __init__(self, in_graph: PracticeNodes) -> None:
        self._in_graph = in_graph
        self._found: dict[str, list[Node]] | None = None
        self._changed: dict[int, Node] = {}
        # The files each node was last put under, by the node's id, so a change looks only at the files it changed.
        self._under: dict[int, set[str] | str] = {}
        # A refresh may hold nodes on another thread while an edit asks for a file's.
        self._taking_turns = threading.RLock()

    def naming(self, file: str) -> list[Node]:
        """Each node that names a line of file, a path from the practice's source root, once."""
        with self._taking_turns:
            self._made_current()
            return self._still_naming(file)

    def naming_where(self, wanted: Callable[[str], bool]) -> list[Node]:
        """Each node that names a line of a file wanted says is one of those asked for, once."""
        with self._taking_turns:
            self._made_current()
            files = [file for file in self._found if wanted(file)]
            return list({id(node): node for file in files for node in self._still_naming(file)}.values())

    def read_from(self, types: frozenset[str] | None = None) -> set[str]:
        """Each file a node is read from, or a node of one of types; a file nodes are only placed in, or
        named by the text of, is none of them."""
        with self._taking_turns:
            self._made_current()
            return {file for file, nodes in self._found.items() if any(self._is_read_from(file, node, types) for node in nodes)}

    def _is_read_from(self, file: str, node: Node, types: frozenset[str] | None) -> bool:
        return (types is None or node.type in types) and node.source is not None and node.source.file == file and not node.is_named_only and self._in_graph.holds_this(node)

    def changed(self, node: Node) -> None:
        """Look at node again when a file is next asked for: it was held, let go of, or given another source or place."""
        if self._found is None:
            return
        with self._taking_turns:
            self._changed[id(node)] = node
            if len(self._changed) > _MANY_CHANGED:
                self.forget()

    def forget(self) -> None:
        """Gather every node again when a file is next asked for."""
        with self._taking_turns:
            self._found = None
            self._changed, self._under = {}, {}

    def _made_current(self) -> None:
        if self._found is None:
            self._gather()
        elif self._changed:
            self._take_changed(self._found)

    def _gather(self) -> None:
        self._found, self._changed = {}, {}
        nodes = [*self._in_graph.nodes(), *self._in_graph.named_only()]
        for node in nodes:
            if (source := node.source) is not None:
                self._found.setdefault(source.file, []).append(node)
                self._under[id(node)] = source.file
        for fact in self._in_graph.practice.reading.facts_naming_lines:
            for node in nodes:
                if fact in node.data:
                    for file in _files_in(node.data[fact]):
                        self._found.setdefault(file, []).append(node)
                    self._under[id(node)] = self._named_by(node)

    def _take_changed(self, found: dict[str, list[Node]]) -> None:
        """Put each changed node under each file it names now and was not under, and take it out of each it no longer
        names, or of every one when it is no longer held, so no dropped node is kept there. A folder's node names each
        of its files, and looking at every node of those files again took a thirtieth of a one-file refresh (card
        2f5349326f11)."""
        changed, self._changed = list(self._changed.values()), {}
        gone: dict[str, set[int]] = {}
        for node in changed:
            before = self._under.pop(id(node), set())
            before = {before} if isinstance(before, str) else before
            now = self._named_by(node) if self._in_graph.holds_this(node) else set()
            if now:
                self._under[id(node)] = now
            for file in now - before:
                found.setdefault(file, []).append(node)
            for file in before - now:
                gone.setdefault(file, set()).add(id(node))
        for file, nodes in gone.items():
            found[file] = [node for node in found.get(file, []) if id(node) not in nodes]
            if not found[file]:
                del found[file]

    def _still_naming(self, file: str) -> list[Node]:
        held = {id(node): node for node in self._found.get(file, []) if file in self._named_by(node) and self._in_graph.holds_this(node)}
        if held:
            self._found[file] = list(held.values())
        else:
            self._found.pop(file, None)
        return list(held.values())

    def _named_by(self, node: Node) -> set[str]:
        files = {node.source.file} if node.source is not None else set()
        for fact in self._in_graph.practice.reading.facts_naming_lines:
            files.update(_files_in(node.data.get(fact)))
        return files


def _files_in(places: dict[str, list] | list[list] | None) -> set[str]:
    """The files places names: each place a file and its lines, by the format it is written in or in a list."""
    return {place[0] for place in (places.values() if isinstance(places, dict) else places or ()) if place}
