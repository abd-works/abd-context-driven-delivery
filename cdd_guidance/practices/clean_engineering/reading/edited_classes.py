"""EditedClasses. What an edit of a class or its members changed of it on the graph, which the facts that compare it with
the rest of the practice read (*ComparedFacts*): the edit puts the change on the graph itself, so the next read of the
file finds nothing changed and would keep facts worked out before the edit, such as the data bags a service takes
(card e8ba6f4fecb3, from 8cb825eafaa2)."""

from __future__ import annotations

from copy import copy
from typing import TYPE_CHECKING

from harness.graph.rule_reach import ChangeSoFar

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

_CLASS = "OoadClass"
_PARAMETER = "Parameter"
# The kinds of edge that join a class to its members, and the one that joins an operation to its parameters.
_JOINS_MEMBERS = frozenset({"owns", "properties"})
_JOINS_PARAMETERS = frozenset({"hasParameter"})
_HOLDS = _JOINS_MEMBERS | _JOINS_PARAMETERS


class EditedClasses:
    """The classes of in_graph at paths, as the graph holds them before an edit."""

    def __init__(self, in_graph: "PracticeNodes", paths: list[str]) -> None:
        self._in_graph = in_graph
        self._paths = paths
        self._before = self._held()

    def changed(self) -> ChangeSoFar | None:
        """What changed of the classes since, as a refresh would say it: the types of the members that came or went, the
        facts whose value changed, and the edges that joined them; none when nothing did."""
        now = self._held()
        apart = self._before.keys() ^ now.keys()
        both = self._before.keys() & now.keys()
        facts = {fact for key in both for fact in self._before[key].keys() | now[key].keys() if self._before[key].get(fact) != now[key].get(fact)}
        if not apart and not facts:
            return None
        types = {key[1] for key in apart}
        edges = (_JOINS_PARAMETERS if _PARAMETER in types else frozenset()) | (_JOINS_MEMBERS if types - {_PARAMETER} else frozenset())
        return ChangeSoFar([], types, facts, set(edges), set(edges), set())

    def _held(self) -> dict[tuple[str, ...], dict]:
        """The facts of each class, member and parameter, by the path of its class, its kind and its names."""
        held = {}
        for path in self._paths:
            for oclass in (node for node in self._in_graph.nodes_at_path(path) if node.type == _CLASS):
                held[path, _CLASS] = _facts(oclass)
                for member in self._under(oclass):
                    held[path, member.type, member.name] = _facts(member)
                    held.update({(path, each.type, member.name, each.name): _facts(each) for each in self._under(member)})
        return held

    def _under(self, node: "Node") -> list["Node"]:
        return [edge.child for edge in self._in_graph.edge_index.leaving(node) if edge.kind in _HOLDS]


def _facts(node: "Node") -> dict:
    """The facts of node as they are now, each list or dict copied, since an edit may change it in place."""
    return {name: copy(value) for name, value in node.facts.items()}
