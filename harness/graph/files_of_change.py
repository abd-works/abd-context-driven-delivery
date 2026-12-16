"""FilesOfChange. The files of one format a change of the Change Log writes, by which a change that waits holds back only
the later changes of its own file (card 5ae6eb761302)."""

from __future__ import annotations

from collections.abc import Callable
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog, FidelityFormat, NodeChange
    from harness.graph.graph import Node, PracticeNodes

# The edits that move a node's path, and with it the files of the nodes under it.
_MOVING = ("rename", "move", "remove")


class FilesOfChange:
    """The files change writes in format, as in_graph, the graph of its practice, places the nodes it names now: the file
    its tools named, when that is format's, the file that held the node in format when the change was made
    (``NodeChange.held_in``), and where the graph writes the node in format; for a code format also the nodes under it,
    whose files name it, and so for a change that moves its path. A drawing draws a node from the files it is written
    in, so in a drawn format they are the files of every format. A change the graph and the log place in no file of
    format goes by the file its tools named."""

    def __init__(self, change: NodeChange, format: str, in_graph: PracticeNodes, log: ChangeLog) -> None:
        self._change = change
        self._format = format
        self._in_graph = in_graph
        self._log = log

    def meet(self, other: FilesOfChange) -> bool:
        """Whether a file this change writes is one other writes too."""
        return not self.files.isdisjoint(other.files)

    @cached_property
    def files(self) -> set[str]:
        change, kept = self._change, self._change.written_at
        # A path a move or an addition names, of a file or of another node, such as the parent a node moves under.
        named = {value for value in change.arguments.values() if isinstance(value, str) and "/" in value and "\n" not in value}
        found = {file for node in self._nodes(named) for file in self._files_of(node)}
        found |= {file for file in named if self._is_written_in(file)}
        found |= {change.held_in.get(self._format, ""), kept.cards.get(self._format, ""), *kept.code.get(self._format, [])} - {""}
        if self._is_written_in(change.file):
            found.add(change.file)
        return found or {change.file}

    @property
    def _is_drawn(self) -> bool:
        # The persistent node's module imports this one.
        from harness.graph.persistent_node import DRAWN_FORMATS

        return self._format in DRAWN_FORMATS

    def _is_written_in(self, file: str) -> bool:
        return self._is_drawn or Format.from_extension(Path(file).suffix).name == self._format

    def _nodes(self, named: set[str]) -> list[Node]:
        """The nodes at the change's path, where the log's later changes took it, and at each path named, with those
        under them when the change or the format writes their files too."""
        now = self._log.path_since(self._change.node_path, self._change.position - 1) if self._change.position else None
        found = [node for path in {self._change.node_path, now or "", *named} - {""} for node in self._in_graph.nodes_at_path(path)]
        if not (Format(self._format).is_code or self._change.operation.startswith(_MOVING)):
            return found
        held, pending = {}, found
        while pending:
            node = pending.pop()
            if id(node) not in held:
                held[id(node)] = node
                pending.extend(node.graph.edges.direct_children(node))
        return list(held.values())

    def _files_of(self, node: Node) -> list[str]:
        # Every file of the format, a second card of a class among them (``Node.all_places``).
        return [place.file for format, place in node.all_places if place.file and (self._is_drawn or format == self._format)]


class FilesHeldBack:
    """The files the changes a fidelity's format (written) has left waiting write there, gathered while a synch goes over
    its changes once, in the order made: a later change of one of them waits behind it. Each change's files are worked
    out once, where working out those of every earlier change again for each took a synch of a few thousand waiting
    changes half an hour (GitHub #249). nodes, the graph of their practice, is asked for only once one waits."""

    def __init__(self, log: ChangeLog, written: FidelityFormat, nodes: Callable[[], PracticeNodes]) -> None:
        self._log = log
        self._written = written
        self._nodes = nodes
        self._left: list[NodeChange] = []
        # The files of the first of them, as many as _counted: worked out when a later change is asked about.
        self._files: set[str] = set()
        self._counted = 0

    def leave(self, change: NodeChange) -> None:
        """Note that change waits, so its files hold back the changes after it."""
        self._left.append(change)

    def holds(self, change: NodeChange) -> bool:
        """Whether a change left waiting is in a file change writes there too."""
        if not self._left:
            return False
        for each in self._left[self._counted:]:
            self._files |= self._files_of(each)
        self._counted = len(self._left)
        return not self._files.isdisjoint(self._files_of(change))

    def written(self, change: NodeChange) -> None:
        """Note that change was written: one that moved a path may have moved the files of those left waiting."""
        if change.path_after(change.node_path) != change.node_path:
            self._files, self._counted = set(), 0

    def _files_of(self, change: NodeChange) -> set[str]:
        return FilesOfChange(change, self._written.format, self._nodes(), self._log).files


def held_back(log: ChangeLog, written: FidelityFormat, change: NodeChange, nodes: Callable[[], PracticeNodes]) -> bool:
    """Whether a change of the log made before change waits for a fidelity's format (written) in a file change writes
    there too, so change waits behind it; nodes, the graph of their practice, is asked for only when one waits."""
    earlier = [each for each in log.waiting_for(written) if each.position < change.position]
    if not earlier:
        return False
    in_graph = nodes()
    files = FilesOfChange(change, written.format, in_graph, log)
    return any(files.meet(FilesOfChange(each, written.format, in_graph, log)) for each in earlier)
