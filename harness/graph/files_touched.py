"""FilesTouched. The files of the nodes an edit made in place touches, which the graph's kept worker takes the nodes of
(*EditedNodes*) in place of the whole graph."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Graph, PracticeNodes
    from harness.graph.nodes_touched import NodesTouched

# How the files an edit touches are named among the readers of what was touched.
_READER = "the edit made in place"


class FilesTouched:
    """*FilesTouched* are the files of every node of a graph touched since they were asked to be followed, read off what
    each practice notes of every change (*NodesTouched*): each node held, let go of, placed, renamed or given a fact,
    each whose leaving edges changed, and each whose violations did. An edit of any kind of node is followed the same
    way, whatever its practice changes for it, where each way of changing the graph had to name its files itself, and one
    that named none left the kept worker to be sent the whole graph by every refresh after it (card 9eb5fa46b8a1)."""

    def __init__(self, graph: Graph) -> None:
        """graph, whose nodes are followed from now on."""
        self._followed = [practice.reading.in_graph for practice in graph.practices.opened.values()]
        for in_graph in self._followed:
            for touched in self._notes_of(in_graph):
                touched.take(_READER)

    def taken(self) -> list[Path] | None:
        """The files of the nodes touched, each once, followed no longer; none when a practice let go of every node, or
        too many were touched to say which."""
        files: dict[Path, None] = {}
        knows_all = True
        for in_graph in self._followed:
            for touched in self._notes_of(in_graph):
                nodes = touched.take(_READER)
                touched.stop_following(_READER)
                knows_all = knows_all and nodes is not None
                files.update(dict.fromkeys(Path(in_graph.source_root) / node.source_file for node in (nodes or {}).values() if node.source_file))
        return list(files) if knows_all else None

    def _notes_of(self, in_graph: PracticeNodes) -> tuple[NodesTouched, ...]:
        return in_graph.touched, in_graph.judged, in_graph.edge_index.parents_touched
