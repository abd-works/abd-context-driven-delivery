"""ScenarioMovedInGraph: a scenario moved to another story, or to the end of its own, in its scenarios file or into
another (*ScenarioMoved*), taken into the knowledge graph in place (card 9d08cfbe8d98)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from cdd_guidance.practices.stories.model.moved_in_graph import StoryMovedInGraph
from cdd_guidance.practices.stories.model.story_section_moved_in_graph import WrittenElsewhere

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance


class ScenarioMovedInGraph:
    """*ScenarioMovedInGraph* is the move of scenario, the node read from left, to path new_path in the scenarios file
    into, both named from the practice's source root: the scenario and every node under it dropped, and read again from
    where they now are, each written at the places its story tests still write it and joined to the nodes of other
    practices, such as the UX interaction that carries a step out, that it was joined to."""

    def __init__(self, nodes: PracticeNodes, practice: PracticeGuidance, scenario: Node, new_path: str, files: tuple[str, str]) -> None:
        self._nodes = nodes
        self._practice = practice
        self._scenario = scenario
        self._old_path, self._new_path = scenario.path, new_path
        self._left, self._into = files
        self._elsewhere = WrittenElsewhere(nodes, self._left, self._into)

    def made(self, read_into: Callable[[], None] | None = None) -> bool:
        """Make the move, reading into with read_into when the move made that file; whether the graph took it."""
        written = self._elsewhere.of([self._scenario])
        joined = self._joined_elsewhere()
        left = StoryMovedInGraph(self._nodes, self._left)
        story = self._nodes.edge_index.direct_parent(self._scenario)
        left._removed(self._scenario)
        left.kept_as_read([story] if story is not None else [])
        if read_into is not None:
            read_into()
        elif not self._added():
            return False
        self._elsewhere.kept({self._now(path): places for path, places in written.items()})
        for edge, at_parent, path in joined:
            for node in self._nodes.nodes_at_path(self._now(path)):
                self._nodes.graph.edges.record(edge.type, *((node, edge.child) if at_parent else (edge.parent, node)), edge.facts)
        return True

    def _added(self) -> bool:
        path = self._new_path.rpartition("/")[0]
        story = next((node for node in self._nodes.nodes_at_path(path) if node.type == "Story"), None)
        into = StoryMovedInGraph(self._nodes, self._into)
        if story is None or not into.scenario_added(self._new_path, path, self._practice):
            return False
        into.kept_as_read([story])
        return True

    def _joined_elsewhere(self) -> list[tuple[Edge, bool, str]]:
        """Each edge that joins the scenario, or a node under it, to a node of another practice, whether the scenario's
        is its parent, and that node's path."""
        under = self._under(self._scenario)
        found = []
        for practice in self._nodes.graph.practices.opened.values():
            index = practice.reading.in_graph.edge_index
            for node in under:
                found += [(edge, True, node.path) for edge in index.leaving(node) if edge.child.practice is not node.practice]
                found += [(edge, False, node.path) for edge in index.reaching(node) if edge.parent.practice is not node.practice]
        return found

    def _under(self, node: Node) -> list[Node]:
        return [node, *(each for child in self._nodes.edge_index.direct_children(node) for each in self._under(child))]

    def _now(self, path: str) -> str:
        return f"{self._new_path}{path[len(self._old_path):]}"
