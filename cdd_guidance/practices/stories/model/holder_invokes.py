"""HolderInvokes. The operations a scenario and a story invoke: the union of what the steps they hold invoke, as the
Stories schema says (``invokes is the union of invokes on these steps``), recorded as their own ``invokes`` edges, so
a view or a rule that asks what a story exercises reads one edge instead of walking every step of it."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree


class HolderInvokes:
    """Each scenario and story invokes what its steps invoke, once each, in the order its steps first invoke it."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree
        self.graph = tree.stories.graph

    def link(self) -> None:
        held: dict[int, tuple[Node, list[Node]]] = {}
        for step in self.tree.every_step():
            invoked = [edge.child for edge in self.graph.edges.from_parent("invokes", step)]
            if not invoked:
                continue
            for holder in (self.tree.scenario_of(step), self.tree.story_of(step)):
                if holder is not None:
                    held.setdefault(id(holder), (holder, []))[1].extend(invoked)
        for holder, invoked in held.values():
            for operation in dict.fromkeys(invoked):
                self.graph.edges.relate("invokes", holder, operation)
